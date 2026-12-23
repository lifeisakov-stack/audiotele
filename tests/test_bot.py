from pathlib import Path

import docx

from bot.knowledge import load_documents, render
from bot.text import split_message


def test_load_documents(tmp_path: Path):
    (tmp_path / "b.md").write_text("Второй", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "a.txt").write_text("Первый", encoding="utf-8")
    (tmp_path / "README.md").write_text("служебный", encoding="utf-8")
    (tmp_path / "empty.md").write_text("  ", encoding="utf-8")
    (tmp_path / "image.png").write_bytes(b"x")
    d = docx.Document()
    d.add_paragraph("Текст из Word")
    d.save(tmp_path / "c.docx")

    docs = load_documents(tmp_path)
    assert [x.name for x in docs] == ["b.md", "c.docx", "sub/a.txt"]
    assert docs[1].text == "Текст из Word"
    assert '<document name="b.md">\nВторой\n</document>' in render(docs)


def test_split_message():
    text = "строка\n" * 1000
    parts = split_message(text, limit=100)
    assert all(len(p) <= 100 for p in parts)
    assert "".join(p + "\n" for p in parts).count("строка") == 1000
    assert split_message("коротко") == ["коротко"]


def test_menu_tree():
    from bot import menu

    kb = Path(__file__).resolve().parent.parent / "knowledge_base"
    seen = 0
    stack = [menu.section(kb, f) for f in menu.SECTION_TITLES]
    while stack:
        node = stack.pop()
        text, markup = menu.render(node)
        assert text.count("<b>") == text.count("</b>")
        for row in markup["inline_keyboard"]:
            for button in row:
                data = button["callback_data"]
                assert len(data.encode()) <= 64
                assert menu.find(kb, data.rsplit(":", 1)[1]) is not None
        if not node.is_dir:
            seen += 1
        stack.extend(node.children)
    assert seen >= 20


def test_search():
    from bot import menu

    kb = Path(__file__).resolve().parent.parent / "knowledge_base"
    assert menu.search(kb, "не работает микрофон")[0].title == "Не работает микрофон"
    assert "VPN" in menu.search(kb, "не подключается vpn")[0].title
    assert menu.search(kb, "привет") == []


def test_kb_images():
    from bot import menu
    kb = Path(__file__).resolve().parents[1] / "knowledge_base"
    public = Path(__file__).resolve().parents[1] / "public"
    for node in menu.all_articles(kb):
        path = menu.image_path(node)
        assert path, f"нет картинки для {node.rel}"
        assert (public / path.split("?")[0].lstrip("/")).exists()
        assert menu.preview(node)["show_above_text"] is True
