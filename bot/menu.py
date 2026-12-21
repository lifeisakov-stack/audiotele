"""Меню бота: кнопки разделов и просмотр инструкций из базы знаний без ИИ.

Разделы — это подпапки базы знаний (см. knowledge_base/README.md).
"""

import re
from dataclasses import dataclass
from pathlib import Path

INSTALL = "📦 Установка программ"
PROBLEMS = "🛠 Технические неполадки"
CONTACT_IT = "👨‍💻 Обратиться к IT-специалисту"
ASK_AI = "🤖 Спросить у AI"

# кнопка → папка базы знаний
SECTIONS = {INSTALL: "ustanovka", PROBLEMS: "neispravnosti"}
SECTION_TITLES = {folder: title for title, folder in SECTIONS.items()}

MAIN_KEYBOARD = {
    "keyboard": [[{"text": INSTALL}], [{"text": PROBLEMS}], [{"text": ASK_AI}], [{"text": CONTACT_IT}]],
    "resize_keyboard": True,
    "is_persistent": True,
}

SECTION_HINT = {
    "ustanovka": "Выберите инструкцию:",
    "neispravnosti": (
        "Выберите проблему из списка.\n"
        "Если вашей проблемы здесь нет — просто напишите её своими словами."
    ),
}

AI_PROMPT = (
    "Напишите ваш вопрос или проблему своими словами — AI-помощник ответит по базе знаний компании. "
    "Если ответа в базе нет, обращение передадут IT-специалисту."
)

IT_PROMPT = (
    "Опишите проблему одним сообщением: что случилось, на каком компьютере / в какой программе. "
    "Я передам обращение IT-специалисту."
)
IT_SENT = "Обращение передано IT-специалисту. Ожидайте ответа."
IT_NOT_SET = (
    "Передача обращений IT-специалисту пока не настроена. "
    "Обратитесь, пожалуйста, к руководителю группы (РГ) или дежурному оператору."
)


@dataclass(frozen=True)
class Article:
    folder: str
    stem: str
    title: str
    path: Path


def _title(path: Path) -> str:
    first = path.read_text(encoding="utf-8").strip().splitlines()[0]
    return first.lstrip("#").strip() or path.stem


def button_text(title: str) -> str:
    short = title.split(" (")[0]
    return short if len(short) <= 60 else short[:57] + "..."


def articles(kb_dir: Path, folder: str) -> list[Article]:
    paths = sorted((kb_dir / folder).glob("*.md"))
    return [Article(folder, p.stem, _title(p), p) for p in paths if p.name.lower() != "readme.md"]


def find(kb_dir: Path, folder: str, stem: str) -> Article | None:
    return next((a for a in articles(kb_dir, folder) if a.stem == stem), None)


def section_keyboard(kb_dir: Path, folder: str) -> dict:
    rows = [
        [{"text": button_text(a.title), "callback_data": f"a:{folder}:{a.stem}"}]
        for a in articles(kb_dir, folder)
    ]
    return {"inline_keyboard": rows}


def back_keyboard(folder: str) -> dict:
    return {"inline_keyboard": [[{"text": "« Назад к списку", "callback_data": f"s:{folder}"}]]}


def article_text(article: Article) -> str:
    """Markdown → простой текст для Telegram."""
    text = article.path.read_text(encoding="utf-8").strip()
    text = re.sub(r"^#+\s*", "", text, flags=re.M)
    return text
