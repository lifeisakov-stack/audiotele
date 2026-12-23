"""Хранилище обращений (Upstash Redis через REST API, без сторонних библиотек).

Подключается из Vercel Marketplace (Upstash → Redis). Переменные окружения создаются сами:
KV_REST_API_URL / KV_REST_API_TOKEN (или UPSTASH_REDIS_REST_URL / UPSTASH_REDIS_REST_TOKEN).
Без них бот и сайт работают как раньше, просто без номеров и истории обращений.
"""

import json
import os
import time
import urllib.request

STATUSES = {"new": "🆕 Новое", "work": "🔧 В работе", "done": "✅ Решено"}


def _conf() -> tuple[str, str] | None:
    url = os.environ.get("KV_REST_API_URL") or os.environ.get("UPSTASH_REDIS_REST_URL")
    tok = os.environ.get("KV_REST_API_TOKEN") or os.environ.get("UPSTASH_REDIS_REST_TOKEN")
    return (url.rstrip("/"), tok) if url and tok else None


def enabled() -> bool:
    return _conf() is not None


def _pipeline(*commands: list) -> list:
    url, tok = _conf()
    req = urllib.request.Request(
        url + "/pipeline", data=json.dumps(list(commands)).encode(),
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        out = json.loads(r.read())
    for item in out:
        if "error" in item:
            raise RuntimeError(item["error"])
    return [item.get("result") for item in out]


def _owner_key(owner: str) -> str:
    return f"owner:{owner}"


def create(owner: str, name: str, source: str, text: str, header: str, fields: dict | None = None) -> dict:
    n = _pipeline(["INCR", "ticket:seq"])[0]
    now = int(time.time())
    t = {"n": n, "owner": owner, "name": name, "source": source, "header": header,
         "fields": fields or {}, "status": "new", "created": now, "updated": now, "unread": False,
         "messages": [{"from": "user", "text": text, "ts": now}]}
    _pipeline(["SET", f"ticket:{n}", json.dumps(t, ensure_ascii=False)],
              ["LPUSH", _owner_key(owner), n], ["LTRIM", _owner_key(owner), 0, 99])
    return t


def get(n: int) -> dict | None:
    raw = _pipeline(["GET", f"ticket:{n}"])[0]
    return json.loads(raw) if raw else None


def save(t: dict) -> None:
    t["updated"] = int(time.time())
    _pipeline(["SET", f"ticket:{t['n']}", json.dumps(t, ensure_ascii=False)])


def add_message(t: dict, who: str, text: str) -> dict:
    t["messages"].append({"from": who, "text": text, "ts": int(time.time())})
    if who == "it":
        t["unread"] = True
        if t["status"] == "new":
            t["status"] = "work"
    elif t["status"] == "done":
        t["status"] = "work"  # сотрудник написал в решённое обращение — снова в работе
    save(t)
    return t


def for_owner(owner: str, limit: int = 50) -> list[dict]:
    ids = _pipeline(["LRANGE", _owner_key(owner), 0, limit - 1])[0] or []
    if not ids:
        return []
    raws = _pipeline(["MGET", *[f"ticket:{i}" for i in ids]])[0]
    return [json.loads(r) for r in raws if r]
