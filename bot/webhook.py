"""Режим вебхука для Vercel: Telegram присылает каждое сообщение POST-запросом.

Каждый запрос обрабатывается отдельно, поэтому бот отвечает на каждый вопрос
независимо (без памяти о прошлых сообщениях).
"""

import asyncio
import hashlib
import json
import logging
import os
import urllib.request
from pathlib import Path

import anthropic

from .assistant import make_assistant
from .escalation import FORWARDED, GREETING, NOT_FORWARDED, it_chat_id, it_message, is_unanswered, no_access
from .knowledge import load_documents
from .text import split_message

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
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def answer(question: str) -> str:
    assistant = make_assistant(max_turns=1)
    knowledge_dir = ROOT / os.environ.get("KNOWLEDGE_DIR", "knowledge_base")
    assistant.set_knowledge(load_documents(knowledge_dir))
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


def handle_update(update: dict) -> None:
    message = update.get("message") or {}
    text = message.get("text")
    if not text:
        return
    chat_id = message["chat"]["id"]
    if text.startswith("/id"):
        telegram("sendMessage", {"chat_id": chat_id, "text": f"ID этого чата: {chat_id}"})
        return
    if text.startswith("/"):
        telegram("sendMessage", {"chat_id": chat_id, "text": GREETING})
        return
    if not allowed(message.get("from", {}).get("id", 0)):
        telegram("sendMessage", {"chat_id": chat_id, "text": no_access(message.get("from", {}).get("id", 0))})
        return
    telegram("sendChatAction", {"chat_id": chat_id, "action": "typing"})
    reply = answer(text)
    if is_unanswered(reply):
        it_chat = it_chat_id()
        reply = NOT_FORWARDED
        if it_chat:
            try:
                telegram("sendMessage", {"chat_id": it_chat, "text": it_message(message.get("from", {}), text)})
                reply = FORWARDED
            except Exception:
                log.exception("Не удалось переслать обращение IT-специалисту")
    for part in split_message(reply):
        telegram("sendMessage", {"chat_id": chat_id, "text": part})


def set_webhook(host: str) -> dict:
    return telegram(
        "setWebhook",
        {
            "url": f"https://{host}/api/webhook",
            "secret_token": webhook_secret(),
            "allowed_updates": ["message"],
            "drop_pending_updates": True,
        },
    )
