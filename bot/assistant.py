"""Ответы на вопросы через Claude по базе знаний.

Вся база знаний кладётся в системный промпт и кешируется (prompt caching),
поэтому повторные вопросы стоят дёшево. Контекст модели — 1M токенов, этого
хватает на базу знаний в несколько тысяч страниц.
"""

import logging

import anthropic

from .knowledge import Document, render

log = logging.getLogger(__name__)

INSTRUCTIONS = """Ты — ассистент компании audiotele. Отвечаешь сотрудникам и клиентам \
на вопросы, опираясь ТОЛЬКО на базу знаний компании ниже.

Правила:
- Отвечай на языке вопроса, по делу и коротко.
- Используй только факты из базы знаний. Ничего не выдумывай: ни цен, ни сроков, \
ни контактов, ни условий.
- Если конкретной проблемы пользователя нет в базе знаний (или вопрос не о технических \
проблемах), ответь ровно одним словом: {marker}
- В конце ответа укажи источник: «Источник: <имя документа>».
- Пиши обычным текстом без Markdown-разметки (без **, #, таблиц): ответ показывается в Telegram.

<knowledge_base>
{knowledge}
</knowledge_base>"""

NO_ANSWER_MARKER = "НЕТ_В_БАЗЕ"

NOT_ANSWERED = "Не получилось ответить на этот вопрос. Попробуйте переформулировать."


class Assistant:
    def __init__(self, model: str, effort: str, max_turns: int):
        self.client = anthropic.AsyncAnthropic()
        self.model = model
        self.effort = effort
        self.max_turns = max_turns
        self.system: list[dict] = []
        self.doc_count = 0
        # chat_id -> история сообщений (только дописывается, см. ask())
        self.histories: dict[int, list] = {}

    def set_knowledge(self, docs: list[Document]) -> None:
        self.system = [
            {
                "type": "text",
                "text": INSTRUCTIONS.format(knowledge=render(docs), marker=NO_ANSWER_MARKER),
                "cache_control": {"type": "ephemeral", "ttl": "1h"},
            }
        ]
        self.doc_count = len(docs)
        # Новая база знаний = новый системный промпт: старые диалоги начинаем заново.
        self.histories.clear()

    def reset(self, chat_id: int) -> None:
        self.histories.pop(chat_id, None)

    async def ask(self, chat_id: int, question: str) -> str:
        history = self.histories.get(chat_id, [])
        # История только дописывается (так работает кеш и проверка thinking-блоков);
        # когда она слишком длинная, начинаем диалог с чистого листа.
        if len(history) >= self.max_turns * 2:
            history = []
        messages = history + [{"role": "user", "content": question}]

        response = await self.client.beta.messages.create(
            model=self.model,
            max_tokens=16000,
            system=self.system,
            messages=messages,
            output_config={"effort": self.effort},
            # Если модель откажется отвечать, API сам повторит запрос на запасной модели.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        log.info(
            "chat=%s usage: in=%s cache_read=%s cache_write=%s out=%s",
            chat_id,
            response.usage.input_tokens,
            response.usage.cache_read_input_tokens,
            response.usage.cache_creation_input_tokens,
            response.usage.output_tokens,
        )

        if response.stop_reason == "refusal":
            self.histories[chat_id] = history
            return NOT_ANSWERED

        text = "\n".join(b.text for b in response.content if b.type == "text").strip()
        # Ответ модели сохраняем целиком (вместе с thinking-блоками), без изменений.
        self.histories[chat_id] = messages + [
            {"role": "assistant", "content": response.content}
        ]
        return text or NOT_ANSWERED


class OpenAIAssistant:
    """Тот же бот, но ответы генерирует ChatGPT (OpenAI API)."""

    def __init__(self, model: str, max_turns: int):
        import openai

        self.client = openai.AsyncOpenAI()
        self.model = model
        self.max_turns = max_turns
        self.system = ""
        self.doc_count = 0
        self.histories: dict[int, list] = {}

    def set_knowledge(self, docs: list[Document]) -> None:
        self.system = INSTRUCTIONS.format(knowledge=render(docs), marker=NO_ANSWER_MARKER)
        self.doc_count = len(docs)
        self.histories.clear()

    def reset(self, chat_id: int) -> None:
        self.histories.pop(chat_id, None)

    async def ask(self, chat_id: int, question: str) -> str:
        history = self.histories.get(chat_id, [])[-self.max_turns * 2 :]
        messages = history + [{"role": "user", "content": question}]
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": self.system}] + messages,
        )
        text = (response.choices[0].message.content or "").strip()
        log.info("chat=%s openai usage: %s", chat_id, response.usage)
        if not text:
            return NOT_ANSWERED
        self.histories[chat_id] = messages + [{"role": "assistant", "content": text}]
        return text


def make_assistant(max_turns: int):
    """ChatGPT, если задан OPENAI_API_KEY и не задан ANTHROPIC_API_KEY; иначе Claude."""
    import os

    if os.environ.get("OPENAI_API_KEY") and not os.environ.get("ANTHROPIC_API_KEY"):
        return OpenAIAssistant(os.environ.get("OPENAI_MODEL", "gpt-5.6-terra"), max_turns)
    return Assistant(
        model=os.environ.get("CLAUDE_MODEL", "claude-opus-5-5"),
        effort=os.environ.get("CLAUDE_EFFORT", "low"),
        max_turns=max_turns,
    )
