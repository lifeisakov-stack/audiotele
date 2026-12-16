TG_LIMIT = 4000


def split_message(text: str, limit: int = TG_LIMIT) -> list[str]:
    """Делит длинный ответ на части, которые влезают в одно сообщение Telegram."""
    parts = []
    while len(text) > limit:
        cut = text.rfind("\n", 0, limit)
        if cut <= 0:
            cut = limit
        parts.append(text[:cut])
        text = text[cut:].lstrip("\n")
    parts.append(text)
    return parts
