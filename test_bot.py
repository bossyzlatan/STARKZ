from telegram.ext import ApplicationBuilder, MessageHandler, filters

async def echo(update, context):
    await update.message.reply_text("I'm alive: " + update.message.text)

app = ApplicationBuilder().token("9129649302:AAHXKBct6KtmPdd1bZjRBQW-8fcmdbvMHzc").build()
app.add_handler(MessageHandler(filters.TEXT, echo))
app.run_polling()
