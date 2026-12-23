"""Режим вебхука для Vercel: Telegram присылает каждое сообщение POST-запросом.

Каждый запрос обрабатывается отдельно, поэтому бот отвечает на каждый вопрос
независимо (без памяти о прошлых сообщениях).
"""

import asyncio
import hashlib
import html
import json
import logging
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

import anthropic

from .assistant import make_assistant
from .escalation import FORWARDED, GREETING, NOT_FORWARDED, it_chat_id, it_message, is_unanswered, no_access
from . import menu
from .knowledge import load_documents
from .text import TG_LIMIT, split_message

log = logging.getLogger("audiotele.webhook")

ROOT = Path(__file__).resolve().parent.parent


def token() -> str:
    value = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not value:
        raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN")
    return value


def webhook_secret() -> str:
    # Секрет для проверки, что запрос пришёл от Telegram; выводится из токена бота.
    return hashlib.sha256(("webhook:" + token()).encode()).hexdigest()


def telegram(method: str, payload: dict) -> dict:
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token()}/{method}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            # редкие обрывы связи с Telegram — повторяем запрос
            if attempt == 2:
                raise
            time.sleep(0.5 * (attempt + 1))


def knowledge_dir() -> Path:
    return ROOT / os.environ.get("KNOWLEDGE_DIR", "knowledge_base")


def answer(question: str) -> str:
    assistant = make_assistant(max_turns=1)
    assistant.set_knowledge(load_documents(knowledge_dir()))
    try:
        return asyncio.run(assistant.ask(0, question))
    except anthropic.RateLimitError:
        return "Слишком много запросов, попробуйте через минуту."
    except anthropic.APIStatusError as e:
        log.error("Claude API error %s: %s", e.status_code, e.message)
        return "Сервис временно недоступен, попробуйте позже."
    except anthropic.APIConnectionError:
        log.exception("Нет связи с Claude API")
        return "Нет связи с сервисом, попробуйте позже."
    except Exception:
        log.exception("Ошибка при получении ответа")
        return "Сервис временно недоступен, попробуйте позже."


def allowed(user_id: int) -> bool:
    ids = {int(x) for x in os.environ.get("ALLOWED_USER_IDS", "").replace(" ", "").split(",") if x}
    return not ids or user_id in ids


def send(chat_id: int, text: str, markup: dict | None = None, html: bool = False,
         preview: dict | None = None) -> None:
    parts = split_message(text)
    for i, part in enumerate(parts):
        payload = {"chat_id": chat_id, "text": part}
        if html:
            payload["parse_mode"] = "HTML"
            payload["link_preview_options"] = (preview if preview and i == 0 else {"is_disabled": True})
        if markup and i == len(parts) - 1:
            payload["reply_markup"] = markup
        telegram("sendMessage", payload)


def forward_to_it(user: dict, text: str, header: str) -> bool:
    it_chat = it_chat_id()
    if not it_chat:
        return False
    try:
        telegram("sendMessage", {"chat_id": it_chat, "text": it_message(user, text, header)})
        return True
    except Exception:
        log.exception("Не удалось переслать обращение IT-специалисту")
        return False


def show(chat_id: int, node: menu.Node, message_id: int | None = None) -> None:
    """Показать раздел/статью. При нажатии кнопки — заменить текущее сообщение, а не слать новое."""
    text, markup = menu.render(node)
    link_preview = menu.preview(node)
    if message_id and len(text) <= TG_LIMIT:
        try:
            telegram("editMessageText", {
                "chat_id": chat_id, "message_id": message_id, "text": text,
                "parse_mode": "HTML", "link_preview_options": link_preview,
                "reply_markup": markup,
            })
            return
        except Exception:
            log.warning("Не удалось изменить сообщение, отправляю новое", exc_info=True)
    send(chat_id, text, markup, html=True, preview=link_preview)


def handle_callback(query: dict) -> None:
    telegram("answerCallbackQuery", {"callback_query_id": query["id"]})
    user_id = query.get("from", {}).get("id", 0)
    message = query.get("message") or {}
    chat_id = message.get("chat", {}).get("id")
    if chat_id is None:
        return
    if not allowed(user_id):
        send(chat_id, no_access(user_id))
        return
    if query.get("data") == "m":
        # «Назад в меню»: убрать экран раздела (и подсказку под ним) и вернуть клавиатуру меню
        message_id = message.get("message_id")
        ids = [message_id] if message_id else []
        if message_id and (message.get("text") or "").startswith(menu.IT_PROMPT_TITLE):
            ids.append(message_id + 1)  # подсказка «Напишите обращение…» идёт сразу следом
        for mid in ids:
            try:
                telegram("deleteMessage", {"chat_id": chat_id, "message_id": mid})
            except Exception:
                pass
        send(chat_id, menu.MENU_SHOWN, menu.MAIN_KEYBOARD)
        return
    data = query.get("data") or ""
    if data.startswith("f:"):
        handle_feedback(chat_id, message, data)
        return
    kind, _, node_id = data.partition(":")
    node = menu.find(knowledge_dir(), node_id) if kind in ("n", "o") else None
    if node is None:
        send(chat_id, menu.NOT_FOUND, menu.MAIN_KEYBOARD, html=True)
        return
    show(chat_id, node, message.get("message_id") if kind == "n" else None)


def handle_feedback(chat_id: int, message: dict, data: str) -> None:
    """Кнопки «👍 Помогло» / «👎 Не помогло» под инструкцией."""
    _, mark, node_id = data.split(":", 2)
    node = menu.find(knowledge_dir(), node_id)
    if node is None:
        return
    # убрать кнопки оценки, оставив «Назад»
    keyboard = (message.get("reply_markup") or {}).get("inline_keyboard", [])
    rest = [row for row in keyboard if not any(b.get("callback_data", "").startswith("f:") for b in row)]
    try:
        telegram("editMessageReplyMarkup", {"chat_id": chat_id, "message_id": message.get("message_id"),
                                            "reply_markup": {"inline_keyboard": rest}})
    except Exception:
        pass
    if mark == "+":
        send(chat_id, menu.FEEDBACK_THANKS)
    elif not it_chat_id():
        send(chat_id, menu.IT_NOT_SET, menu.MAIN_KEYBOARD, html=True)
    else:
        send(chat_id, menu.not_helped_prompt(node.title),
             {"force_reply": True, "input_field_placeholder": "Что не получилось?"})


def replied_user_id(message: dict) -> int | None:
    """ID сотрудника из обращения, на которое ответили (строка «От: … id 123)»)."""
    replied = message.get("reply_to_message") or {}
    if not replied.get("from", {}).get("is_bot"):
        return None
    found = re.findall(r"id (\d+)\)", replied.get("text") or replied.get("caption") or "")
    return int(found[-1]) if found else None


def handle_it_reply(message: dict) -> bool:
    """IT-специалист ответил на обращение — доставить ответ сотруднику. True, если обработано."""
    it_chat = it_chat_id()
    if not it_chat or message.get("chat", {}).get("id") != it_chat:
        return False
    target = replied_user_id(message)
    if target is None:
        return False
    try:
        if message.get("text"):
            footer = f"\n\n<i>{menu.IT_ANSWER_FOOTER}</i>"
            send(target, menu.IT_ANSWER_HEADER + html.escape(message["text"]) + footer, html=True)
        else:  # фото, файл, голосовое — копируем как есть
            send(target, menu.IT_ANSWER_HEADER + f"<i>{menu.IT_ANSWER_FOOTER}</i>", html=True)
            telegram("copyMessage", {"chat_id": target, "from_chat_id": it_chat, "message_id": message["message_id"]})
        telegram("sendMessage", {"chat_id": it_chat, "text": "✅ Ответ отправлен сотруднику.",
                                 "reply_parameters": {"message_id": message["message_id"]}})
    except Exception:
        log.exception("Не удалось доставить ответ сотруднику %s", target)
        telegram("sendMessage", {"chat_id": it_chat, "text": (
            "❌ Не удалось отправить ответ: сотрудник, возможно, остановил бота.")})
    return True


def handle_update(update: dict) -> None:
    if "callback_query" in update:
        handle_callback(update["callback_query"])
        return
    message = update.get("message") or {}
    if handle_it_reply(message):
        return
    text = message.get("text")
    if not text:
        return
    chat_id = message["chat"]["id"]
    user = message.get("from", {})
    if text.startswith("/id"):
        telegram("sendMessage", {"chat_id": chat_id, "text": f"ID этого чата: {chat_id}"})
        return
    if text.startswith("/"):
        send(chat_id, menu.greeting(user.get("first_name")), menu.MAIN_KEYBOARD, html=True)
        return
    if not allowed(user.get("id", 0)):
        send(chat_id, no_access(user.get("id", 0)))
        return

    text = menu.ALIASES.get(text, text)
    if text in menu.SECTIONS:
        show(chat_id, menu.section(knowledge_dir(), menu.SECTIONS[text]))
        return
    if text == menu.ASK_AI:
        send(chat_id, menu.AI_PROMPT, menu.BACK_TO_MENU, html=True)
        return
    if text == menu.REMOTE:
        send(chat_id, menu.REMOTE_TEXT, menu.remote_keyboard(knowledge_dir()), html=True)
        return
    if text == menu.CONTACT_IT:
        if not it_chat_id():
            send(chat_id, menu.IT_NOT_SET, menu.MAIN_KEYBOARD, html=True)
            return
        send(chat_id, menu.IT_PROMPT, menu.BACK_TO_MENU, html=True)
        send(chat_id, menu.IT_REPLY_HINT, {"force_reply": True, "input_field_placeholder": "Опишите проблему"})
        return
    replied = message.get("reply_to_message") or {}
    if replied.get("from", {}).get("is_bot") and (replied.get("text") or "").startswith((menu.IT_PROMPT_TITLE, menu.IT_REPLY_HINT)):
        ok = forward_to_it(user, text, "Обращение к IT-специалисту (кнопка в боте)")
        send(chat_id, menu.IT_SENT if ok else menu.IT_NOT_SET, menu.MAIN_KEYBOARD, html=True)
        return
    if replied.get("from", {}).get("is_bot") and (replied.get("text") or "").startswith(menu.NOT_HELPED_PREFIX):
        m = re.search(menu.NOT_HELPED_TITLE_RE, replied.get("text") or "")
        title = m.group(1) if m else "—"
        ok = forward_to_it(user, text, f"Не помогла инструкция «{title}»")
        send(chat_id, menu.IT_SENT if ok else menu.IT_NOT_SET, menu.MAIN_KEYBOARD, html=True)
        return
    if replied.get("from", {}).get("is_bot") and (replied.get("text") or "").startswith(menu.IT_ANSWER_TITLE):
        ok = forward_to_it(user, text, "Ответ сотрудника на сообщение IT-специалиста")
        send(chat_id, menu.IT_SENT if ok else menu.IT_NOT_SET, menu.MAIN_KEYBOARD, html=True)
        return

    telegram("sendChatAction", {"chat_id": chat_id, "action": "typing"})
    reply = answer(text)
    if is_unanswered(reply):
        reply = FORWARDED if forward_to_it(user, text, "Новое обращение (решения нет в базе знаний)") else NOT_FORWARDED
    found = menu.search(knowledge_dir(), text, limit=3)
    if found:
        send(chat_id, reply + "\n\n" + menu.SEARCH_TITLE, {"inline_keyboard": menu.search_rows(found)})
    else:
        send(chat_id, reply, menu.MAIN_KEYBOARD)


def set_profile() -> None:
    """Описание и команды бота, которые видны в Telegram до нажатия «Начать»."""
    telegram("setMyDescription", {"description": (
        "Виртуальный помощник IT-службы компании Audiotele.\n\n"
        "• Инструкции по установке программ\n"
        "• Решение технических неполадок\n"
        "• Ответы AI-помощника по базе знаний\n"
        "• Обращение к IT-специалисту"
    )})
    telegram("setMyShortDescription", {"short_description": "Техническая поддержка сотрудников Audiotele"})
    telegram("setMyCommands", {"commands": [
        {"command": "start", "description": "Главное меню"},
        {"command": "id", "description": "Узнать мой Telegram ID"},
    ]})


def set_webhook(host: str) -> dict:
    try:
        set_profile()
    except Exception:
        log.exception("Не удалось обновить описание бота")
    return telegram(
        "setWebhook",
        {
            "url": f"https://{host}/api/webhook",
            "secret_token": webhook_secret(),
            "allowed_updates": ["message", "callback_query"],
            "drop_pending_updates": True,
        },
    )
