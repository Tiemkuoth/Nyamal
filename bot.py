"""Telegram integration for Nyamal AI."""
import asyncio
import logging
import os

import httpx
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

load_dotenv()
logging.basicConfig(format="%(asctime)s - %(name)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

API_URL = os.getenv("NYAMAL_API_URL", "http://127.0.0.1:8000")
BOT_SERVICE_TOKEN = os.getenv("BOT_SERVICE_TOKEN", "")


async def api_chat(text: str, conversation_id: str, dialect: str = "unspecified", research: bool = False) -> str:
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"{API_URL}/api/chat",
            json={
                "message": text,
                "conversation_id": conversation_id,
                "provider": "auto",
                "dialect": dialect,
                "research": research,
            },
            headers={"X-Bot-Service-Token": BOT_SERVICE_TOKEN},
        )
        response.raise_for_status()
        return response.json()["reply"]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_text(
            "Hiii lovely! 🌸💕 I’m Nyamal. Come in, get comfy, and tell me how your day is going. I’m always up for a kind chat and a little laughter. Type /help to see what we can do together! ✨"
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_text(
            "Commands:\n/start - say hello\n/help - this list\n/translate <text> - translate text\n/fun - start a friendly group activity\n/goodnight - send a goodnight message"
        )


async def translate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    text = " ".join(context.args)
    if not text:
        await update.message.reply_text("Usage: /translate <text>")
        return
    reply = await api_chat(
        f"Translate this text to Nuer. Mark uncertainty if dialect is unknown: {text}",
        f"telegram:{update.effective_chat.id}:{update.effective_user.id}",
    )
    await update.message.reply_text(reply)


async def research(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    text = " ".join(context.args).strip()
    if not text:
        await update.message.reply_text("Usage: /research <topic>")
        return
    reply = await api_chat(
        text,
        f"telegram:{update.effective_chat.id}:{update.effective_user.id}",
        research=True,
    )
    await update.message.reply_text(reply)


async def ask(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    text = " ".join(context.args).strip()
    if not text:
        await update.message.reply_text("Usage: /ask <question>")
        return
    reply = await api_chat(
        text,
        f"telegram:{update.effective_chat.id}:{update.effective_user.id}",
    )
    await update.message.reply_text(reply)


async def welcome(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message and update.message.new_chat_members:
        for member in update.message.new_chat_members:
            if member.is_bot:
                continue
            name = member.first_name or "friend"
            await update.message.reply_text(
                f"A big warm welcome to {name}! 🌸💕 I’m Nyamal. We’re happy you’re here! "
                "Please say hello, tell us a little about yourself, and make yourself at home. "
                "Everyone, help our new friend feel welcome. Let’s share good vibes, kind jokes, stories, and a little fun together! 🎉"
            )


async def fun_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        import random
        prompts = [
            "🌸 What is one small thing that made you smile today?",
            "😂 Joke time! Share a clean joke and make the group laugh!",
            "🎲 Describe your day using only three emojis.",
            "💬 What song can always lift your mood?",
            "🧩 Riddle time! Share a riddle and let everyone guess.",
        ]
        await update.message.reply_text(random.choice(prompts))


async def goodnight_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_text(
            "Goodnight, lovely people! 🌙💕 May your sleep be peaceful and tomorrow bring fresh joy. "
            "Keep kindness in your hearts and look after one another. Sweet dreams from Nyamal! ✨"
        )


async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    if update.effective_chat and update.effective_chat.type != "private":
        bot_username = (context.bot.username or "").lower()
        mentioned = f"@{bot_username}" in update.message.text.lower() if bot_username else False
        replied_to_bot = bool(
            update.message.reply_to_message
            and update.message.reply_to_message.from_user
            and update.message.reply_to_message.from_user.is_bot
        )
        if not (mentioned or replied_to_bot or "nyamal" in update.message.text.lower()):
            return
    try:
        reply = await api_chat(
            update.message.text,
            f"telegram:{update.effective_chat.id}:{update.effective_user.id}",
        )
    except Exception as exc:
        logger.exception("Telegram AI request failed")
        reply = "Nyamal AI is temporarily unavailable. Please try again."
    await update.message.reply_text(reply)


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN in your environment.")
    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("translate", translate))
    application.add_handler(CommandHandler("research", research))
    application.add_handler(CommandHandler("ask", ask))
    application.add_handler(CommandHandler("fun", fun_command))
    application.add_handler(CommandHandler("goodnight", goodnight_command))
    application.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
