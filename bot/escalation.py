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


URGENCY_MARK = {"low": "🟢", "normal": "🟡", "high": "🔴"}
# Длинные заголовки из кода → короткая пометка источника в IT-чате
SOURCE = {
    "Обращение к IT-специалисту (кнопка в боте)": "бот",
    "Обращение к IT-специалисту (с сайта)": "сайт",
    "Новое обращение (решения нет в базе знаний)": "бот · нет в базе",
    "Вопрос AI-помощнику с сайта (решения нет в базе знаний)": "сайт · нет в базе",
    "Ответ сотрудника на сообщение IT-специалиста": "ответ сотрудника",
    "Сообщение сотрудника": "💬 дописал",
}


def it_message(user: dict, question: str, header: str = "Новое обращение (решения нет в базе знаний)",
               ticket: int | None = None, fields: dict | None = None) -> str:
    """Короткая карточка обращения для IT-чата. Сотрудник с сайта — user без "id"."""
    fields = fields or {}
    name = " ".join(x for x in (user.get("first_name"), user.get("last_name")) if x) or "—"
    source = SOURCE.get(header, header.replace("Не помогла инструкция", "👎"))
    mark = URGENCY_MARK.get(fields.get("urgency"), "📩")
    who = name
    if user.get("id"):
        who += f" · @{user['username']}" if user.get("username") else ""
        who += f" (id {user['id']})"
    top = " · ".join(x for x in (f"{mark} №{ticket}" if ticket else mark, who, source) if x)
    lines = [top]
    extra = " · ".join(x for x in (fields.get("workplace") and f"🖥 {fields['workplace']}",
                                   fields.get("project") and f"📁 {fields['project']}") if x)
    if extra:
        lines.append(extra)
    lines += ["", question]
    if not user.get("id") and not ticket:
        lines += ["", "⚠️ С сайта, база не подключена — ответ через РГ."]
    return "\n".join(lines)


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
