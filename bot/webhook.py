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
from .escalation import (FORWARDED, GREETING, NOT_FORWARDED, it_chat_id, it_message, is_unanswered,
                         no_access, ticket_number)
from . import menu, store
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


def status_keyboard(n: int, status: str) -> dict:
    def btn(code: str, label: str) -> dict:
        mark = "• " if status == code else ""
        return {"text": mark + label, "callback_data": f"t:{code[0]}:{n}"}
    return {"inline_keyboard": [[btn("work", "🔧 В работе"), btn("done", "✅ Решено")]]}


def open_ticket(user: dict, text: str, header: str, owner: str | None = None,
                fields: dict | None = None) -> tuple[bool, int | None]:
    """Завести обращение (если подключена база) и отправить его в IT-чат. → (отправлено, номер)."""
    it_chat = it_chat_id()
    if not it_chat:
        return False, None
    n = None
    if store.enabled():
        owner = owner or (f"tg:{user['id']}" if user.get("id") else None)
        if owner:
            try:
                name = " ".join(x for x in (user.get("first_name"), user.get("last_name")) if x) or "—"
                n = store.create(owner, name, "tg" if user.get("id") else "web", text, header, fields)["n"]
            except Exception:
                log.exception("Не удалось сохранить обращение")
    try:
        payload = {"chat_id": it_chat, "text": it_message(user, text, header, n, fields)}
        if n:
            payload["reply_markup"] = status_keyboard(n, "new")
        telegram("sendMessage", payload)
        return True, n
    except Exception:
        log.exception("Не удалось переслать обращение IT-специалисту")
        return False, n


def forward_to_it(user: dict, text: str, header: str) -> bool:
    return open_ticket(user, text, header)[0]


def followup_to_it(t: dict, user: dict, text: str) -> bool:
    """Сотрудник дописал в своё обращение — переслать в IT-чат с тем же номером."""
    it_chat = it_chat_id()
    if not it_chat:
        return False
    try:
        telegram("sendMessage", {
            "chat_id": it_chat, "text": it_message(user, text, "Сообщение сотрудника", t["n"], t.get("fields")),
            "reply_markup": status_keyboard(t["n"], t["status"])})
        return True
    except Exception:
        log.exception("Не удалось переслать сообщение по обращению")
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
    if (query.get("data") or "").startswith("t:") and chat_id == it_chat_id():
        handle_status(query, message)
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


def handle_status(query: dict, message: dict) -> None:
    """Кнопки «🔧 В работе» / «✅ Решено» под обращением в IT-чате."""
    _, code, n = query["data"].split(":", 2)
    status = {"w": "work", "d": "done"}.get(code)
    if not status or not store.enabled():
        return
    t = store.get(int(n))
    if t is None:
        return
    who = query.get("from", {}).get("first_name") or "IT"
    if t["status"] != status:
        t["status"] = status
        t["messages"].append({"from": "status", "text": f"{store.STATUSES[status]} · {who}", "ts": int(time.time())})
        t["unread"] = True
        store.save(t)
        if t["owner"].startswith("tg:"):
            try:
                send(int(t["owner"][3:]), f"№{t['n']} · {store.STATUSES[status]}")
            except Exception:
                log.warning("Не удалось уведомить сотрудника о статусе", exc_info=True)
    try:
        telegram("editMessageReplyMarkup", {"chat_id": message["chat"]["id"], "message_id": message["message_id"],
                                            "reply_markup": status_keyboard(t["n"], status)})
    except Exception:
        pass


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
    replied = message.get("reply_to_message") or {}
    if not replied.get("from", {}).get("is_bot"):
        return False
    target = replied_user_id(message)
    n = ticket_number((replied.get("text") or replied.get("caption") or "").split("\n", 1)[0])
    t = None
    if n and store.enabled():
        try:
            t = store.get(n)
        except Exception:
            log.exception("Не удалось прочитать обращение %s", n)
    if target is None and t is None:
        if n or "сайт" in (replied.get("text") or "").split("\n", 1)[0]:
            telegram("sendMessage", {"chat_id": it_chat, "reply_parameters": {"message_id": message["message_id"]},
                                     "text": "❌ Не доставлено: обращение с сайта, база не подключена. Свяжитесь через РГ."})
            return True
        return False
    reply_text = message.get("text") or message.get("caption") or ""
    if t is not None:
        store.add_message(t, "it", reply_text or "📎 IT-специалист отправил файл — его можно получить через РГ.")
    try:
        if target is not None:
            header = menu.it_answer_header(n)
            if message.get("text"):
                footer = f"\n\n<i>{menu.IT_ANSWER_FOOTER}</i>"
                send(target, header + html.escape(message["text"]) + footer, html=True)
            else:  # фото, файл, голосовое — копируем как есть
                send(target, header + f"<i>{menu.IT_ANSWER_FOOTER}</i>", html=True)
                telegram("copyMessage", {"chat_id": target, "from_chat_id": it_chat, "message_id": message["message_id"]})
            done = "✅ Доставлено"
        else:
            done = "✅ Доставлено на сайт"
            if not message.get("text"):
                done += " (только текст — файлы на сайт не доходят)"
        telegram("sendMessage", {"chat_id": it_chat, "text": done,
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
    if message["chat"].get("type") != "private":
        return  # в группах (например, IT-группе) бот отвечает только на ответы к обращениям и /id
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
    if text == menu.ORDER:
        send(chat_id, menu.ORDER_TEXT, menu.order_keyboard(), html=True)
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
    if replied.get("from", {}).get("is_bot") and (replied.get("text") or "").startswith(menu.IT_ANSWER_TITLES):
        n = ticket_number((replied.get("text") or "").split("\n", 1)[0])
        t = store.get(n) if n and store.enabled() else None
        if t is not None and t["owner"] == f"tg:{user.get('id')}":
            store.add_message(t, "user", text)
            ok = followup_to_it(t, user, text)
        else:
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
