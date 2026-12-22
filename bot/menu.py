"""Меню бота: кнопки разделов и просмотр инструкций из базы знаний без ИИ.

Разделы — это подпапки базы знаний (см. knowledge_base/README.md).
Тексты этого модуля отправляются с parse_mode=HTML.
"""

import hashlib
import html
import re
from dataclasses import dataclass, field
from pathlib import Path

INSTALL = "📦 Установка программ"
PROBLEMS = "🛠 Неисправности"
ASK_AI = "🤖 AI-помощник"
CONTACT_IT = "👨‍💻 IT-специалист"
REMOTE = "🏠 Бот для удалёнщиков"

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
        [{"text": REMOTE}],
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
        f"<b>{REMOTE}</b>\n"
        "Техподдержка для сотрудников на удалённой работе.\n\n"
        f"<b>{CONTACT_IT}</b>\n"
        "Передать обращение специалисту IT-службы.\n\n"
        "Выберите раздел в меню ниже 👇"
    )


AI_PROMPT = (
    f"<b>{ASK_AI}</b>\n{LINE}\n\n"
    "Опишите ваш вопрос или проблему своими словами.\n"
    "Я найду решение в базе знаний компании."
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
IT_ANSWER_TITLE = "💬 Ответ IT-специалиста"
IT_ANSWER_HEADER = (
    f"<b>{IT_ANSWER_TITLE}</b>\n{LINE}\n\n"
)
IT_ANSWER_FOOTER = "Чтобы ответить специалисту — нажмите «Ответить» на этом сообщении."
IT_REPLY_HINT = "✍️ Напишите обращение в ответ на это сообщение:"
BACK_TO_MENU = {"inline_keyboard": [[{"text": "◀️ Назад в меню", "callback_data": "m"}]]}
MENU_SHOWN = "Главное меню 👇"
IT_SENT = (
    "✅ <b>Обращение принято</b>\n\n"
    "Ваше обращение передано IT-специалисту. Ответ придёт сюда, в этот чат."
)
IT_NOT_SET = (
    "ℹ️ Передача обращений IT-специалисту временно недоступна.\n"
    "Пожалуйста, обратитесь к руководителю группы (РГ) или дежурному оператору."
)
REMOTE_SUPPORT_URL = "https://t.me/ATL_Support_Bot"
REMOTE_NIGHT_URL = "https://t.me/ATJiraBot"
REMOTE_TEXT = (
    f"<b>{REMOTE}</b>\n{LINE}\n\n"
    "Техподдержка для сотрудников, которые работают из дома.\n\n"
    "🕘 <b>Пн–Пт, 9:00–18:00</b> — бот техподдержки удалёнщиков @ATL_Support_Bot.\n"
    "🌙 <b>Выходные и будни после 18:00</b> — дежурный бот @ATJiraBot.\n\n"
    "Ниже — инструкции по удалённой работе (Удалёнка 2.0, VPN, антивирус)."
)


def remote_keyboard(kb_dir: Path) -> dict:
    rows = [
        [{"text": "🕘 Техподдержка (Пн–Пт 9:00–18:00)", "url": REMOTE_SUPPORT_URL}],
        [{"text": "🌙 Дежурный бот (вечер и выходные)", "url": REMOTE_NIGHT_URL}],
    ]
    remote = next((c for c in section(kb_dir, "ustanovka").children if c.path.name.endswith("udalennaya_rabota")), None)
    if remote:
        rows.append([{"text": "📄 Инструкции по удалённой работе", "callback_data": f"n:{remote.id}"}])
    return {"inline_keyboard": rows}


NOT_FOUND = "Инструкция не найдена. Пожалуйста, откройте раздел заново."


@dataclass
class Node:
    """Папка (раздел/категория) или статья базы знаний."""

    path: Path
    rel: str
    title: str
    parent: "Node | None" = None
    children: list["Node"] = field(default_factory=list)

    @property
    def is_dir(self) -> bool:
        return self.path.is_dir()

    @property
    def id(self) -> str:
        return hashlib.sha1(self.rel.encode()).hexdigest()[:12]

    @property
    def section(self) -> str:
        return self.rel.split("/")[0]


def _title(path: Path) -> str:
    first = path.read_text(encoding="utf-8").strip().splitlines()[0]
    return first.lstrip("#").strip() or path.stem


def button_text(title: str) -> str:
    short = title.split(" (")[0]
    return short if len(short) <= 60 else short[:57] + "..."


def _build(kb_dir: Path, path: Path, title: str, parent: Node | None) -> Node:
    node = Node(path, path.relative_to(kb_dir).as_posix(), title, parent)
    if path.is_dir():
        for child in sorted(path.iterdir()):
            if child.is_dir():
                readme = child / "README.md"
                node.children.append(_build(kb_dir, child, _title(readme) if readme.exists() else child.name, node))
            elif child.suffix == ".md" and child.name.lower() != "readme.md":
                node.children.append(_build(kb_dir, child, _title(child), node))
    return node


def section(kb_dir: Path, folder: str) -> Node:
    return _build(kb_dir, kb_dir / folder, SECTION_TITLES[folder], None)


def find(kb_dir: Path, node_id: str) -> Node | None:
    stack = [section(kb_dir, f) for f in SECTION_TITLES]
    while stack:
        node = stack.pop()
        if node.id == node_id:
            return node
        stack.extend(node.children)
    return None


def _breadcrumbs(node: Node) -> str:
    names = []
    while node:
        names.append(node.title)
        node = node.parent
    return " › ".join(html.escape(n) for n in reversed(names))


def _hint(node: Node) -> str:
    if any(c.is_dir for c in node.children):
        return "Выберите категорию:"
    if node.section == "neispravnosti":
        return f"Выберите вашу проблему:\n\n<i>Нет вашей проблемы? Воспользуйтесь разделом «{ASK_AI}».</i>"
    return "Выберите инструкцию:"


def render(node: Node) -> tuple[str, dict]:
    """Текст и кнопки для папки или статьи."""
    back = []
    if node.parent:
        back = [[{"text": "◀️ Назад", "callback_data": f"n:{node.parent.id}"}]]
    if not node.is_dir:
        return article_text(node.path), {"inline_keyboard": back}
    rows = []
    for c in node.children:
        label = c.title if c.is_dir else f"📄 {button_text(c.title)}"
        rows.append([{"text": label, "callback_data": f"n:{c.id}"}])
    text = f"<b>{_breadcrumbs(node)}</b>\n{LINE}\n\n{_hint(node)}"
    return text, {"inline_keyboard": rows + back}


def article_text(path: Path) -> str:
    """Markdown статьи → HTML для Telegram: заголовки жирным, остальное как есть."""
    lines = []
    for raw in path.read_text(encoding="utf-8").strip().splitlines():
        line = html.escape(raw)
        m = re.match(r"^(#+)\s*(.*)$", line)
        if m and len(m.group(1)) == 1:
            lines += [f"📘 <b>{m.group(2)}</b>", LINE]
        elif m:
            lines.append(f"<b>▪️ {m.group(2)}</b>")
        else:
            lines.append(re.sub(r"^(\s*)- ", r"\1• ", line))
    return "\n".join(lines)
