"""Telegram-бот audiotele: отвечает на вопросы по базе знаний."""

import logging
from pathlib import Path

import anthropic
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from .assistant import make_assistant
from .config import Config
from .knowledge import SUPPORTED, load_documents
from .text import split_message
from .escalation import FORWARDED, GREETING, NOT_FORWARDED, it_chat_id, it_message, is_unanswered, no_access

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("audiotele")

class Bot:
    def __init__(self, config: Config):
        self.config = config
        self.assistant = make_assistant(config.max_turns)
        self.reload()

    def reload(self) -> int:
        self.config.knowledge_dir.mkdir(parents=True, exist_ok=True)
        docs = load_documents(self.config.knowledge_dir)
        self.assistant.set_knowledge(docs)
        log.info("Загружено документов: %d", len(docs))
        return len(docs)

    def allowed(self, update: Update) -> bool:
        ids = self.config.allowed_user_ids | self.config.admin_ids
        return not self.config.allowed_user_ids or update.effective_user.id in ids

    def is_admin(self, update: Update) -> bool:
        return update.effective_user.id in self.config.admin_ids

    async def start(self, update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
        text = GREETING + "\n\n/reset — начать диалог заново"
        if self.is_admin(update):
            text += (
                "\n\nАдмин: пришлите файл (.md, .txt, .pdf, .docx), чтобы добавить "
                "его в базу знаний.\n/reload — перечитать папку базы знаний\n"
                "/docs — список документов"
            )
        await update.message.reply_text(text)

    async def chat_id(self, update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
        await update.message.reply_text(f"ID этого чата: {update.effective_chat.id}")

    async def reset(self, update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
        self.assistant.reset(update.effective_chat.id)
        await update.message.reply_text("Диалог начат заново.")

    async def reload_cmd(self, update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
        if not self.is_admin(update):
            return
        n = self.reload()
        await update.message.reply_text(f"База знаний перечитана: {n} документов.")

    async def docs(self, update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
        if not self.is_admin(update):
            return
        names = [d.name for d in load_documents(self.config.knowledge_dir)]
        await update.message.reply_text("\n".join(names) or "База знаний пуста.")

    async def upload(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self.is_admin(update):
            await update.message.reply_text("Загружать документы могут только администраторы.")
            return
        doc = update.message.document
        name = Path(doc.file_name or "document").name
        if Path(name).suffix.lower() not in SUPPORTED:
            await update.message.reply_text("Поддерживаются файлы: .md, .txt, .pdf, .docx")
            return
        target = self.config.knowledge_dir / name
        file = await context.bot.get_file(doc.file_id)
        await file.download_to_drive(target)
        n = self.reload()
        await update.message.reply_text(f"Добавлен «{name}». В базе {n} документов.")

    async def question(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self.allowed(update):
            await update.message.reply_text(no_access(update.effective_user.id))
            return
        if self.assistant.doc_count == 0:
            await update.message.reply_text("База знаний пока пуста.")
            return
        await context.bot.send_chat_action(update.effective_chat.id, ChatAction.TYPING)
        try:
            answer = await self.assistant.ask(update.effective_chat.id, update.message.text)
        except anthropic.RateLimitError:
            answer = "Слишком много запросов, попробуйте через минуту."
        except anthropic.APIStatusError as e:
            log.error("Claude API error %s: %s", e.status_code, e.message)
            answer = "Сервис временно недоступен, попробуйте позже."
        except anthropic.APIConnectionError:
            log.exception("Нет связи с Claude API")
            answer = "Нет связи с сервисом, попробуйте позже."
        except Exception:
            log.exception("Ошибка при получении ответа")
            answer = "Сервис временно недоступен, попробуйте позже."
        if is_unanswered(answer):
            answer = NOT_FORWARDED
            if it_chat_id():
                try:
                    user = update.effective_user.to_dict()
                    await context.bot.send_message(it_chat_id(), it_message(user, update.message.text))
                    answer = FORWARDED
                except Exception:
                    log.exception("Не удалось переслать обращение IT-специалисту")
        for part in split_message(answer):
            await update.message.reply_text(part)

    def run(self) -> None:
        app = Application.builder().token(self.config.telegram_token).build()
        app.add_handler(CommandHandler("start", self.start))
        app.add_handler(CommandHandler("help", self.start))
        app.add_handler(CommandHandler("reset", self.reset))
        app.add_handler(CommandHandler("reload", self.reload_cmd))
        app.add_handler(CommandHandler("docs", self.docs))
        app.add_handler(CommandHandler("id", self.chat_id))
        app.add_handler(MessageHandler(filters.Document.ALL, self.upload))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.question))
        log.info("Бот запущен")
        app.run_polling()


def main() -> None:
    Bot(Config.from_env()).run()


if __name__ == "__main__":
    main()
