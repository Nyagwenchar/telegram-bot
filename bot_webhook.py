from flask import Flask, request
import os
from bot import application, db, BOT_TOKEN

app = Flask(__name__)

@app.route('/')
def home():
    return "Telegram Crypto Bot is running!"

@app.route('/webhook/' + BOT_TOKEN, methods=['POST'])
def webhook():
    update = Update.de_json(request.get_json(), application.bot)
    application.update_queue.put(update)
    return 'ok'

@app.route('/health')
def health():
    return {"status": "healthy", "database": "postgresql"}

if __name__ == '__main__':
    db.init_db()
    port = int(os.getenv('PORT', 8443))
    app.run(host='0.0.0.0', port=port)