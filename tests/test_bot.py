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


def test_menu_sections():
    from bot import menu

    kb = Path(__file__).resolve().parent.parent / "knowledge_base"
    for folder in menu.SECTION_TITLES:
        items = menu.articles(kb, folder)
        assert items, folder
        for row in menu.section_keyboard(kb, folder)["inline_keyboard"]:
            assert len(row[0]["callback_data"].encode()) <= 64
        text = menu.article_text(items[0])
        assert not text.startswith("#")
