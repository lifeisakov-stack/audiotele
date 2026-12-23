"""Сайт-помощник (веб-версия бота): вход по общему паролю, разделы, AI, обращение в IT.

Все запросы — POST /api/app с JSON {"action": ..., ...}.
Сессия — подписанный токен (без базы данных): имя сотрудника + срок действия.
"""

import base64
import hashlib
import hmac
import html
import json
import os
import re
import time

from . import menu
from .escalation import FORWARDED, NOT_FORWARDED, is_unanswered
from .webhook import answer, forward_to_it, knowledge_dir, token

SESSION_DAYS = 30


class AppError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def site_password() -> str:
    return os.environ.get("SITE_PASSWORD", "")


def _key() -> bytes:
    # Смена пароля сайта автоматически разлогинивает всех.
    return hashlib.sha256(f"webapp:{token()}:{site_password()}".encode()).digest()


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def make_session(name: str) -> str:
    body = _b64(json.dumps({"n": name, "e": int(time.time()) + SESSION_DAYS * 86400}).encode())
    sig = _b64(hmac.new(_key(), body.encode(), hashlib.sha256).digest())
    return f"{body}.{sig}"


def check_session(value: str) -> str:
    try:
        body, sig = value.split(".", 1)
        expected = _b64(hmac.new(_key(), body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, expected):
            raise ValueError
        data = json.loads(_unb64(body))
        if data["e"] < time.time():
            raise ValueError
        return data["n"]
    except Exception:
        raise AppError(401, "Войдите заново")


def _linkify(text: str) -> str:
    return re.sub(r"(https?://[^\s<]+)", r'<a href="\1" target="_blank" rel="noopener">\1</a>', text)


def _tree(node: menu.Node) -> dict:
    item = {"id": node.id, "title": node.title}
    if node.is_dir:
        item["children"] = [_tree(c) for c in node.children]
    return item


def _parents(node: menu.Node) -> list[menu.Node]:
    result = []
    while node.parent:
        node = node.parent
        result.insert(0, node)
    return result


def _web_user(name: str) -> dict:
    # Формат как у пользователя Telegram, но без «id N)» — на сайт ответить через бота нельзя.
    return {"first_name": name}


IT_WEB_NOTE = "\n\n(с сайта: ответ через бота не дойдёт — свяжитесь с сотрудником через РГ)"


def handle(payload: dict, session: str | None) -> dict:
    action = payload.get("action")
    if not site_password():
        raise AppError(503, "Сайт ещё не настроен: не задан пароль (SITE_PASSWORD).")

    if action == "login":
        name = " ".join(str(payload.get("name", "")).split())[:60]
        if not name:
            raise AppError(400, "Введите ваше имя и фамилию")
        if not hmac.compare_digest(str(payload.get("password", "")), site_password()):
            time.sleep(1)  # замедляем подбор пароля
            raise AppError(403, "Неверный пароль")
        return {"session": make_session(name), "name": name}

    name = check_session(session or "")

    if action == "tree":
        return {"sections": [_tree(menu.section(knowledge_dir(), f)) for f in menu.SECTION_TITLES],
                "remote": {"support": menu.REMOTE_SUPPORT_URL, "night": menu.REMOTE_NIGHT_URL}}

    if action == "article":
        node = menu.find(knowledge_dir(), str(payload.get("id", "")))
        if node is None or node.is_dir:
            raise AppError(404, menu.NOT_FOUND)
        return {"title": node.title, "html": _linkify(menu.article_text(node.path)),
                "image": menu.image_path(node)}

    if action == "search":
        query = str(payload.get("q", ""))[:200]
        return {"results": [{"id": n.id, "title": n.title,
                             "where": " › ".join(x.title for x in _parents(n))}
                            for n in menu.search(knowledge_dir(), query, limit=8)]}

    if action == "ask":
        question = str(payload.get("question", "")).strip()[:2000]
        if not question:
            raise AppError(400, "Напишите вопрос")
        reply = answer(question)
        forwarded = False
        if is_unanswered(reply):
            forwarded = forward_to_it(_web_user(name), question + IT_WEB_NOTE,
                                      "Новое обращение с сайта (решения нет в базе знаний)")
            reply = FORWARDED if forwarded else NOT_FORWARDED
        return {"answer": _linkify(html.escape(reply)), "forwarded": forwarded}

    if action == "it":
        text = str(payload.get("text", "")).strip()[:3000]
        if not text:
            raise AppError(400, "Опишите проблему")
        if not forward_to_it(_web_user(name), text + IT_WEB_NOTE, "Обращение к IT-специалисту (с сайта)"):
            raise AppError(503, "Передача обращений временно недоступна. Обратитесь к РГ или дежурному оператору.")
        return {"ok": True}

    raise AppError(400, "Неизвестное действие")
