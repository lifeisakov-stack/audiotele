"""Передача обращения IT-специалисту, если ответа нет в базе знаний."""

import os

from .assistant import NO_ANSWER_MARKER

GREETING = (
    "Здравствуйте! Выберите раздел кнопками внизу или просто опишите вашу техническую "
    "проблему — я подскажу, как её решить, а если решения нет в базе знаний, "
    "передам ваше обращение IT-специалисту."
)

FORWARDED = (
    "К сожалению, решения этой проблемы нет в базе знаний.\n\n"
    "✅ Ваше обращение передано IT-специалисту.\n"
    "Также вы можете сообщить о проблеме руководителю группы (РГ) или дежурному оператору."
)
NOT_FORWARDED = (
    "К сожалению, решения этой проблемы нет в базе знаний.\n\n"
    "Пожалуйста, обратитесь к руководителю группы (РГ) или дежурному оператору."
)


def it_chat_id() -> int | None:
    value = os.environ.get("IT_CHAT_ID", "").strip()
    return int(value) if value.lstrip("-").isdigit() else None


def is_unanswered(answer: str) -> bool:
    return NO_ANSWER_MARKER in answer


FIELD_TITLES = {"workplace": "🖥 Рабочее место", "project": "📁 Проект", "urgency": "⚡ Срочность"}
URGENCY = {"low": "Не срочно", "normal": "Обычная", "high": "🔥 Срочно — не могу работать"}


def it_message(user: dict, question: str, header: str = "Новое обращение (решения нет в базе знаний)",
               ticket: int | None = None, fields: dict | None = None) -> str:
    """Текст обращения для IT-чата. Сотрудник с сайта — user без "id"."""
    name = " ".join(x for x in (user.get("first_name"), user.get("last_name")) if x) or "—"
    if user.get("id"):
        username = f"@{user['username']}" if user.get("username") else "без username"
        who = f"От: {name} ({username}, id {user.get('id')})"
        hint = "↩️ Чтобы ответить сотруднику — нажмите «Ответить» на этом сообщении."
    else:
        who = f"От: {name} (с сайта)"
        hint = ("↩️ Ответьте на это сообщение — ответ появится у сотрудника на сайте в «Мои обращения»."
                if ticket else "⚠️ Обращение с сайта: ответ через бота не дойдёт — свяжитесь с сотрудником через РГ.")
    title = f"📩 Обращение №{ticket} · {header}" if ticket else header
    lines = [title, who]
    for key, label in FIELD_TITLES.items():
        value = (fields or {}).get(key)
        if value:
            lines.append(f"{label}: {URGENCY.get(value, value) if key == 'urgency' else value}")
    return "\n".join(lines) + f"\nПроблема: {question}\n\n{hint}"


def ticket_number(text: str) -> int | None:
    import re
    m = re.search(r"№(\d+)", text or "")
    return int(m.group(1)) if m else None


def no_access(user_id: int) -> str:
    return (
        "🔒 Доступ к боту не предоставлен.\n\n"
        f"Ваш Telegram ID: {user_id}\n"
        "Чтобы получить доступ, обратитесь в IT-отдел и сообщите этот номер."
    )
