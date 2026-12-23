"""Меню бота: кнопки разделов и просмотр инструкций из базы знаний без ИИ.

Разделы — это подпапки базы знаний (см. knowledge_base/README.md).
Тексты этого модуля отправляются с parse_mode=HTML.
"""

import hashlib
import html
import json
import os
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

# Раздел «по приколу» — чтобы убрать, удалите ORDER из MAIN_KEYBOARD и плитку на сайте
ORDER = "🍕 Заказать"
ORDER_LINKS = [
    ("🍕 Заказать пиццу", "https://dodopizza.uz/tashkent"),
    ("🍗 Заказать KFC", "https://kfc.uz/"),
    ("🍺 Заказать пиво", "https://eda.yandex.uz/"),
]
ORDER_TEXT = (
    "<b>🍕 Заказать</b>\n\n"
    "Техника починена — можно и перекусить 😎\n"
    "🍺 Пиво — строго после смены!"
)

# кнопка → папка базы знаний
SECTIONS = {INSTALL: "ustanovka", PROBLEMS: "neispravnosti"}
SECTION_TITLES = {folder: title for title, folder in SECTIONS.items()}

MAIN_KEYBOARD = {
    "keyboard": [
        [{"text": INSTALL}, {"text": PROBLEMS}],
        [{"text": ASK_AI}, {"text": CONTACT_IT}],
        [{"text": REMOTE}, {"text": ORDER}],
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
    "• номер рабочего места и проект;\n"
    "• насколько срочно (можете ли работать).\n\n"
    "Обращение будет передано специалисту IT-службы."
)
IT_ANSWER_TITLE = "💬 Ответ IT"
IT_ANSWER_TITLES = (IT_ANSWER_TITLE, "💬 Ответ IT-специалиста")  # второй — у старых сообщений
IT_ANSWER_HEADER = (
    f"<b>{IT_ANSWER_TITLE}</b>\n{LINE}\n\n"
)
def it_answer_header(n: int | None) -> str:
    title = f"{IT_ANSWER_TITLE} · №{n}" if n else IT_ANSWER_TITLE
    return f"<b>{title}</b>\n\n"


IT_ANSWER_FOOTER = "↩️ Чтобы ответить — нажмите «Ответить»"
IT_REPLY_HINT = "✍️ Напишите обращение в ответ на это сообщение:"
BACK_TO_MENU = {"inline_keyboard": [[{"text": "◀️ Назад в меню", "callback_data": "m"}]]}
MENU_SHOWN = "Главное меню 👇"
IT_SENT = "✅ Передано IT-специалисту. Ответ придёт сюда."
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


def order_keyboard() -> dict:
    return {"inline_keyboard": [[{"text": t, "url": u}] for t, u in ORDER_LINKS]}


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


def all_articles(kb_dir: Path) -> list[Node]:
    result, stack = [], [section(kb_dir, f) for f in SECTION_TITLES]
    while stack:
        node = stack.pop()
        if node.is_dir:
            stack.extend(node.children)
        else:
            result.append(node)
    return result


_STOP = {"не", "нет", "что", "как", "мне", "меня", "у", "в", "на", "и", "с", "по", "для", "это",
         "делать", "почему", "когда", "где", "очень", "все", "всё", "или", "так", "уже"}


def _stems(text: str) -> set[str]:
    """Грубая «основа» слова: первые 5 букв — чтобы «микрофон», «микрофона», «микрофоном» совпадали."""
    words = re.findall(r"[a-zа-яё0-9]+", text.lower().replace("ё", "е"))
    return {w[:5] for w in words if len(w) >= 3 and w not in _STOP} - {"работ"}


def search(kb_dir: Path, query: str, limit: int = 5) -> list[Node]:
    """Поиск инструкций по словам запроса: совпадения в заголовке весят больше."""
    q = _stems(query)
    if not q:
        return []
    scored = []
    for node in all_articles(kb_dir):
        title = _stems(node.title)
        body = _stems(node.path.read_text(encoding="utf-8"))
        score = 3 * len(q & title) + len(q & body)
        if score:
            scored.append((score, node.title, node))
    scored.sort(key=lambda x: (-x[0], x[1]))
    if not scored:
        return []
    best = scored[0][0]
    # отсекаем случайные совпадения по одному общему слову
    return [n for score, _, n in scored[:limit] if score * 2 >= best]


def search_rows(nodes: list[Node]) -> list[list[dict]]:
    # «o:» — открыть статью новым сообщением, не затирая ответ AI
    return [[{"text": f"📄 {button_text(n.title)}", "callback_data": f"o:{n.id}"}] for n in nodes]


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


FEEDBACK_THANKS = "Спасибо! Рады, что инструкция помогла 🙌"
NOT_HELPED_PREFIX = "✍️ Опишите, что не получилось"
NOT_HELPED_TITLE_RE = r"по инструкции «(.+?)»"
SEARCH_TITLE = "🔎 Похожие инструкции:"


def not_helped_prompt(title: str) -> str:
    return f"{NOT_HELPED_PREFIX} по инструкции «{title}» — ответом на это сообщение. Я передам IT-специалисту:"


def feedback_row(node: Node) -> list[dict]:
    return [
        {"text": "👍 Помогло", "callback_data": f"f:+:{node.id}"},
        {"text": "👎 Не помогло", "callback_data": f"f:-:{node.id}"},
    ]


def render(node: Node) -> tuple[str, dict]:
    """Текст и кнопки для папки или статьи."""
    back = []
    if node.parent:
        back = [[{"text": "◀️ Назад", "callback_data": f"n:{node.parent.id}"}]]
    if not node.is_dir:
        return article_text(node.path), {"inline_keyboard": [feedback_row(node)] + back}
    rows = []
    for c in node.children:
        label = c.title if c.is_dir else f"📄 {button_text(c.title)}"
        rows.append([{"text": label, "callback_data": f"n:{c.id}"}])
    text = f"<b>{_breadcrumbs(node)}</b>\n{LINE}\n\n{_hint(node)}"
    return text, {"inline_keyboard": rows + back}


_IMAGES_FILE = Path(__file__).with_name("kb_images.json")
_IMAGES = json.loads(_IMAGES_FILE.read_text()) if _IMAGES_FILE.exists() else {}


def image_path(node: Node) -> str | None:
    """Адрес картинки-инструкции статьи на сайте (с версией, чтобы Telegram не держал старую)."""
    if node.is_dir or node.path.stem not in _IMAGES:
        return None
    return f"/kb-img/{node.path.stem}.png?v={_IMAGES[node.path.stem]}"


def preview(node: Node) -> dict:
    """Картинка над текстом статьи в Telegram (через превью ссылки) или без превью."""
    path = image_path(node)
    if not path:
        return {"is_disabled": True}
    base = os.environ.get("PUBLIC_URL", "https://audiotele-bot.vercel.app").rstrip("/")
    return {"url": base + path, "prefer_large_media": True, "show_above_text": True}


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
