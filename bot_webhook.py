import os
import logging
from flask import Flask, request
from telegram import Update, Bot
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

app = Flask(__name__)

# Initialize bot
BOT_TOKEN = os.getenv('BOT_TOKEN')
application = Application.builder().token(BOT_TOKEN).build()

# Add your handlers here (same as before)
# [Include all your command handlers]

@app.route('/')
def home():
    return "Bot is running!"

@app.route('/webhook/' + BOT_TOKEN, methods=['POST'])
def webhook():
    update = Update.de_json(request.get_json(), application.bot)
    application.update_queue.put(update)
    return 'ok'

def main():
    # Initialize database and handlers
    init_db()
    # Add all your handlers to the application
    
    if os.getenv('RENDER'):
        # Set webhook for Render
        webhook_url = f"https://{os.getenv('RENDER_SERVICE_NAME')}.onrender.com/webhook/{BOT_TOKEN}"
        application.bot.set_webhook(webhook_url)
        app.run(host='0.0.0.0', port=int(os.getenv('PORT', 8443)))
    else:
        application.run_polling()

if __name__ == '__main__':
    main()