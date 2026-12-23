"""Сайт-помощник (веб-версия бота): вход по общему паролю, разделы, AI, обращение в IT.

Все запросы — POST /api/app с JSON {"action": ..., ...}.
Сессия — подписанный токен: имя сотрудника, id устройства и срок действия.
Обращения и переписка с IT хранятся в базе (bot/store.py), если она подключена.
"""

import base64
import hashlib
import hmac
import html
import json
import os
import re
import time

from . import menu, store
from .escalation import FORWARDED, NOT_FORWARDED, URGENCY, is_unanswered
from .webhook import answer, followup_to_it, knowledge_dir, open_ticket, token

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


def make_session(name: str, uid: str) -> str:
    body = _b64(json.dumps({"n": name, "u": uid, "e": int(time.time()) + SESSION_DAYS * 86400}).encode())
    sig = _b64(hmac.new(_key(), body.encode(), hashlib.sha256).digest())
    return f"{body}.{sig}"


def check_session(value: str) -> tuple[str, str]:
    try:
        body, sig = value.split(".", 1)
        expected = _b64(hmac.new(_key(), body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, expected):
            raise ValueError
        data = json.loads(_unb64(body))
        if data["e"] < time.time():
            raise ValueError
        # старые сессии без id устройства: обращения привязываются к имени
        return data["n"], data.get("u") or hashlib.sha256(data["n"].lower().encode()).hexdigest()[:32]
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
    # Формат как у пользователя Telegram, но без id — ответ сотруднику идёт на сайт.
    return {"first_name": name}


def _owner(uid: str) -> str:
    return f"web:{uid}"


def _clean(value, limit: int) -> str:
    return " ".join(str(value or "").split())[:limit]


def _summary(t: dict) -> dict:
    first = t["messages"][0]["text"] if t["messages"] else ""
    return {"n": t["n"], "status": t["status"], "status_title": store.STATUSES[t["status"]],
            "text": first[:140], "updated": t["updated"], "created": t["created"], "unread": t.get("unread", False)}


def _my_ticket(uid: str, payload: dict) -> dict:
    try:
        t = store.get(int(payload.get("n", 0)))
    except (TypeError, ValueError):
        t = None
    if t is None or t["owner"] != _owner(uid):
        raise AppError(404, "Обращение не найдено")
    return t


def _ticket_view(t: dict) -> dict:
    fields = dict(t.get("fields") or {})
    if fields.get("urgency"):
        fields["urgency"] = URGENCY.get(fields["urgency"], fields["urgency"])
    return {**_summary(t), "fields": fields, "header": t.get("header", ""),
            "messages": [{"from": m["from"], "html": _linkify(html.escape(m["text"])), "ts": m["ts"]}
                         for m in t["messages"]]}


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
        uid = str(payload.get("device", ""))
        if not re.fullmatch(r"[0-9a-f-]{32,36}", uid):
            uid = os.urandom(16).hex()
        return {"session": make_session(name, uid), "name": name}

    name, uid = check_session(session or "")

    if action == "tree":
        return {"sections": [_tree(menu.section(knowledge_dir(), f)) for f in menu.SECTION_TITLES],
                "remote": {"support": menu.REMOTE_SUPPORT_URL, "night": menu.REMOTE_NIGHT_URL},
                "order": [{"title": t, "url": u} for t, u in menu.ORDER_LINKS]}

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
            forwarded, n = open_ticket(_web_user(name), question,
                                       "Вопрос AI-помощнику с сайта (решения нет в базе знаний)", _owner(uid))
            reply = FORWARDED if forwarded else NOT_FORWARDED
            if n:
                reply += f"\n\nНомер обращения: №{n}. Ответ появится в разделе «Мои обращения»."
        return {"answer": _linkify(html.escape(reply)), "forwarded": forwarded}

    if action == "it":
        text = str(payload.get("text", "")).strip()[:3000]
        if not text:
            raise AppError(400, "Опишите проблему")
        fields = {"workplace": _clean(payload.get("workplace"), 40), "project": _clean(payload.get("project"), 60),
                  "urgency": payload.get("urgency") if payload.get("urgency") in URGENCY else "normal"}
        ok, n = open_ticket(_web_user(name), text, "Обращение к IT-специалисту (с сайта)", _owner(uid), fields)
        if not ok:
            raise AppError(503, "Передача обращений временно недоступна. Обратитесь к РГ или дежурному оператору.")
        return {"ok": True, "n": n}

    if action == "tickets":
        if not store.enabled():
            return {"enabled": False, "tickets": [], "unread": 0}
        items = [_summary(t) for t in store.for_owner(_owner(uid))]
        return {"enabled": True, "tickets": items, "unread": sum(1 for t in items if t["unread"])}

    if action == "ticket":
        if not store.enabled():
            raise AppError(503, "История обращений пока не подключена")
        t = _my_ticket(uid, payload)
        if t.get("unread"):
            t["unread"] = False
            store.save(t)
        return _ticket_view(t)

    if action == "reply":
        if not store.enabled():
            raise AppError(503, "История обращений пока не подключена")
        text = str(payload.get("text", "")).strip()[:3000]
        if not text:
            raise AppError(400, "Напишите сообщение")
        t = store.add_message(_my_ticket(uid, payload), "user", text)
        if not followup_to_it(t, _web_user(name), text):
            raise AppError(503, "Не удалось отправить сообщение. Обратитесь к РГ или дежурному оператору.")
        return _ticket_view(t)

    raise AppError(400, "Неизвестное действие")
