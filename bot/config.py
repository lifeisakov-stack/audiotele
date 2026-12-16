import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _ids(value: str | None) -> set[int]:
    return {int(x) for x in (value or "").replace(" ", "").split(",") if x}


@dataclass(frozen=True)
class Config:
    telegram_token: str
    model: str
    effort: str
    knowledge_dir: Path
    admin_ids: set[int]
    allowed_user_ids: set[int]
    max_turns: int

    @classmethod
    def from_env(cls) -> "Config":
        load_dotenv()
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        if not token:
            raise SystemExit("Не задан TELEGRAM_BOT_TOKEN (см. .env.example)")
        return cls(
            telegram_token=token,
            model=os.environ.get("CLAUDE_MODEL", "claude-opus-5-5"),
            effort=os.environ.get("CLAUDE_EFFORT", "low"),
            knowledge_dir=Path(os.environ.get("KNOWLEDGE_DIR", "knowledge_base")),
            admin_ids=_ids(os.environ.get("ADMIN_IDS")),
            allowed_user_ids=_ids(os.environ.get("ALLOWED_USER_IDS")),
            max_turns=int(os.environ.get("MAX_TURNS", "20")),
        )
