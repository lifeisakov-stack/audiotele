"""Загрузка базы знаний из папки с документами (.md, .txt, .pdf, .docx)."""

import logging
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)

SUPPORTED = {".md", ".txt", ".pdf", ".docx"}


@dataclass(frozen=True)
class Document:
    name: str
    text: str


def read_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".md", ".txt"}:
        return path.read_text(encoding="utf-8")
    if suffix == ".pdf":
        from pypdf import PdfReader

        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    if suffix == ".docx":
        import docx

        d = docx.Document(str(path))
        parts = [p.text for p in d.paragraphs]
        for table in d.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(parts)
    raise ValueError(f"Неподдерживаемый формат: {path.name}")


def load_documents(directory: Path) -> list[Document]:
    docs: list[Document] = []
    # sorted: порядок документов должен быть стабильным, иначе ломается кеш промпта
    for path in sorted(directory.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED:
            continue
        if path.name.startswith(".") or path.name.lower() == "readme.md":
            continue
        try:
            text = read_file(path).strip()
        except Exception:
            log.exception("Не удалось прочитать %s", path)
            continue
        if text:
            docs.append(Document(name=str(path.relative_to(directory)), text=text))
    return docs


def render(docs: list[Document]) -> str:
    return "\n\n".join(
        f'<document name="{d.name}">\n{d.text}\n</document>' for d in docs
    )
