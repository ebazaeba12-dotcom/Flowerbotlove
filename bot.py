import asyncio
import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    ContextTypes,
)
from flower import make_gif

TOKEN = "9080166848:AAGzteysul8UWYRooxlfsByUU-QhJaLGjCI"

pending_gift = {}

class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
    def log_message(self, format, *args):
        pass

def run_health_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! 🌹\nНапиши /love — подарю открытку.\nИли /gift @username — подарить другу."
    )

async def love(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    msg = await update.message.reply_text("Рисую цветок... 🌸")
    path = f"flower_{user.id}.gif"
    await asyncio.to_thread(make_gif, user.first_name, path)
    with open(path, "rb") as f:
        await update.message.reply_animation(
            animation=f, caption=f"💖 {user.first_name}, я тебя люблю 💖"
        )
    os.remove(path)
    await msg.delete()

async def gift(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not ctx.args:
        await update.message.reply_text("Кому подарить? /gift @username или /gift Имя")
        return
    target = ctx.args[0]
    pending_gift[user.id] = target.lstrip("@")
    await update.message.reply_text(f"Готовлю открытку для {target}... 🌹")
    path = f"gift_{user.id}.gif"
    await asyncio.to_thread(make_gif, pending_gift[user.id], path)
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🎁 Подарить", callback_data=f"send:{user.id}")]
    ])
    with open(path, "rb") as f:
        await update.message.reply_animation(
            animation=f, caption=f"Открытка для {target} 💌", reply_markup=keyboard
        )
    os.remove(path)

async def on_button(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    if data.startswith("send:"):
        sender_id = int(data.split(":")[1])
        target = pending_gift.get(sender_id)
        if not target:
            await query.edit_message_caption("⌛ Уже отправлено.")
            return
        path = f"gift_{sender_id}.gif"
        await asyncio.to_thread(make_gif, target, path)
        sender = query.from_user
        try:
            if target.startswith("@"):
                chat = await ctx.bot.get_chat(target)
                with open(path, "rb") as f:
                    await ctx.bot.send_animation(
                        chat_id=chat.id, animation=f,
                        caption=f"💖 {target}, {sender.first_name} дарит тебе цветок 💖"
                    )
            else:
                with open(path, "rb") as f:
                    await ctx.bot.send_animation(
                        chat_id=query.message.chat_id, animation=f,
                        caption=f"💖 {target}, {sender.first_name} дарит тебе цветок 💖"
                    )
        except Exception as e:
            await query.edit_message_caption(f"⚠️ Не смог отправить: {e}")
            return
        os.remove(path)
        pending_gift.pop(sender_id, None)
        await query.edit_message_caption(f"✅ Открытка отправлена для {target}!")

def main():
    threading.Thread(target=run_health_server, daemon=True).start()
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("love", love))
    app.add_handler(CommandHandler("gift", gift))
    app.add_handler(CallbackQueryHandler(on_button))
    app.run_polling()

if __name__ == "__main__":
    main()
