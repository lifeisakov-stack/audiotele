"""Меню бота: кнопки разделов и просмотр инструкций из базы знаний без ИИ.

Разделы — это подпапки базы знаний (см. knowledge_base/README.md).
Тексты этого модуля отправляются с parse_mode=HTML.
"""

import html
import re
from dataclasses import dataclass
from pathlib import Path

INSTALL = "📦 Установка программ"
PROBLEMS = "🛠 Неисправности"
ASK_AI = "🤖 AI-помощник"
CONTACT_IT = "👨‍💻 IT-специалист"

# прежние подписи кнопок — у кого-то в Telegram ещё может висеть старая клавиатура
ALIASES = {
    "🛠 Технические неполадки": PROBLEMS,
    "🤖 Спросить у AI": ASK_AI,
    "👨‍💻 Обратиться к IT-специалисту": CONTACT_IT,
}

# кнопка → папка базы знаний
SECTIONS = {INSTALL: "ustanovka", PROBLEMS: "neispravnosti"}
SECTION_TITLES = {folder: title for title, folder in SECTIONS.items()}

MAIN_KEYBOARD = {
    "keyboard": [
        [{"text": INSTALL}, {"text": PROBLEMS}],
        [{"text": ASK_AI}, {"text": CONTACT_IT}],
    ],
    "resize_keyboard": True,
    "is_persistent": True,
    "input_field_placeholder": "Выберите раздел или опишите проблему",
}

LINE = "━━━━━━━━━━━━━━━━━━"


def greeting(first_name: str | None = None) -> str:
    hello = f"Здравствуйте, {html.escape(first_name)}!" if first_name else "Здравствуйте!"
    return (
        "<b>Audiotele · Техническая поддержка</b>\n"
        f"{LINE}\n\n"
        f"{hello}\n"
        "Я — виртуальный помощник IT-службы. Помогу решить техническую проблему "
        "или найти нужную инструкцию.\n\n"
        f"<b>{INSTALL}</b>\n"
        "Инструкции по установке и настройке программ, сертификатов и VPN.\n\n"
        f"<b>{PROBLEMS}</b>\n"
        "Решения типовых проблем: компьютер, гарнитура, интернет, Naumen.\n\n"
        f"<b>{ASK_AI}</b>\n"
        "Задайте вопрос своими словами — ответ будет найден в базе знаний.\n\n"
        f"<b>{CONTACT_IT}</b>\n"
        "Передать обращение специалисту IT-службы.\n\n"
        "Выберите раздел в меню ниже 👇"
    )


SECTION_HINT = {
    "ustanovka": (
        f"<b>{INSTALL}</b>\n{LINE}\n\n"
        "Выберите нужную инструкцию:"
    ),
    "neispravnosti": (
        f"<b>{PROBLEMS}</b>\n{LINE}\n\n"
        "Выберите вашу проблему из списка.\n"
        f"<i>Если её нет в списке — воспользуйтесь разделом «{ASK_AI}».</i>"
    ),
}

AI_PROMPT = (
    f"<b>{ASK_AI}</b>\n{LINE}\n\n"
    "Опишите ваш вопрос или проблему своими словами.\n"
    "Я найду решение в базе знаний компании. Если решения в базе нет, "
    "обращение будет передано IT-специалисту."
)

IT_PROMPT_TITLE = "Обращение к IT-специалисту"
IT_PROMPT = (
    f"<b>{IT_PROMPT_TITLE}</b>\n{LINE}\n\n"
    "Опишите проблему одним сообщением:\n"
    "• что произошло;\n"
    "• в какой программе или на каком устройстве;\n"
    "• номер рабочего места (если знаете).\n\n"
    "Обращение будет передано специалисту IT-службы."
)
IT_SENT = (
    "✅ <b>Обращение принято</b>\n\n"
    "Ваше обращение передано IT-специалисту. Ожидайте, пожалуйста, ответа."
)
IT_NOT_SET = (
    "ℹ️ Передача обращений IT-специалисту временно недоступна.\n"
    "Пожалуйста, обратитесь к руководителю группы (РГ) или дежурному оператору."
)
NOT_FOUND = "Инструкция не найдена. Пожалуйста, откройте раздел заново."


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
    icon = "📄" if folder == "ustanovka" else "🔹"
    rows = [
        [{"text": f"{icon} {button_text(a.title)}", "callback_data": f"a:{folder}:{a.stem}"}]
        for a in articles(kb_dir, folder)
    ]
    return {"inline_keyboard": rows}


def back_keyboard(folder: str) -> dict:
    return {"inline_keyboard": [[{"text": "◀️ Назад к списку", "callback_data": f"s:{folder}"}]]}


def article_text(article: Article) -> str:
    """Markdown статьи → HTML для Telegram: заголовки жирным, остальное как есть."""
    lines = []
    for raw in article.path.read_text(encoding="utf-8").strip().splitlines():
        line = html.escape(raw)
        m = re.match(r"^(#+)\s*(.*)$", line)
        if m and len(m.group(1)) == 1:
            lines += [f"📘 <b>{m.group(2)}</b>", LINE]
        elif m:
            lines.append(f"<b>▪️ {m.group(2)}</b>")
        else:
            lines.append(re.sub(r"^(\s*)- ", r"\1• ", line))
    return "\n".join(lines)
