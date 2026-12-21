"""Передача обращения IT-специалисту, если ответа нет в базе знаний."""

import os

from .assistant import NO_ANSWER_MARKER

GREETING = (
    "Здравствуйте! Выберите раздел кнопками внизу или просто опишите вашу техническую "
    "проблему — я подскажу, как её решить, а если решения нет в базе знаний, "
    "передам ваше обращение IT-специалисту."
)

FORWARDED = (
    "Решения этой проблемы нет в базе знаний. Я передал ваше обращение IT-специалисту. "
    "Пока можете также сообщить о проблеме руководителю группы (РГ) или дежурному оператору."
)
NOT_FORWARDED = (
    "Решения этой проблемы нет в базе знаний. "
    "Обратитесь, пожалуйста, к руководителю группы (РГ) или дежурному оператору."
)


def it_chat_id() -> int | None:
    value = os.environ.get("IT_CHAT_ID", "").strip()
    return int(value) if value.lstrip("-").isdigit() else None


def is_unanswered(answer: str) -> bool:
    return NO_ANSWER_MARKER in answer


def it_message(user: dict, question: str, header: str = "Новое обращение (решения нет в базе знаний)") -> str:
    name = " ".join(x for x in (user.get("first_name"), user.get("last_name")) if x) or "—"
    username = f"@{user['username']}" if user.get("username") else "без username"
    return (
        f"{header}\n"
        f"От: {name} ({username}, id {user.get('id')})\n"
        f"Проблема: {question}"
    )


def no_access(user_id: int) -> str:
    return (
        "У вас пока нет доступа к этому боту.\n"
        f"Ваш Telegram ID: {user_id}\n"
        "Передайте этот номер руководителю группы (РГ), чтобы вам открыли доступ."
    )
