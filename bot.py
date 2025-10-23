import os
import logging
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
import sqlite3
from datetime import datetime
import requests

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot configuration - use environment variables
BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_IDS = [int(x) for x in os.getenv('ADMIN_IDS', '').split(',') if x]

# Database setup for Render (they provide ephemeral storage)
def init_db():
    conn = sqlite3.connect('/tmp/shop.db')  # Use /tmp for Render
    cursor = conn.cursor()
    
    # Products table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price_usd REAL,
            price_crypto REAL,
            crypto_currency TEXT,
            images TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT TRUE
        )
    ''')
    
    # Orders table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            product_id INTEGER,
            amount_crypto REAL,
            currency TEXT,
            payment_address TEXT,
            payment_status TEXT DEFAULT 'pending',
            tx_hash TEXT,
            admin_approved BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP
        )
    ''')
    
    # Insert sample products if none exist
    cursor.execute("SELECT COUNT(*) FROM products")
    if cursor.fetchone()[0] == 0:
        sample_products = [
            ('Digital Art Pack', 'Beautiful digital artwork collection', 25.0),
            ('E-book Bundle', 'Collection of programming e-books', 15.0),
            ('Software License', 'Premium software license key', 50.0)
        ]
        for name, desc, price in sample_products:
            cursor.execute(
                "INSERT INTO products (name, description, price_usd) VALUES (?, ?, ?)",
                (name, desc, price)
            )
    
    conn.commit()
    conn.close()

def get_db_connection():
    return sqlite3.connect('/tmp/shop.db')

# ... (rest of your bot functions remain the same from previous code)
# [Include all the same functions as in the previous bot.py]

def main():
    # Check required environment variables
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN environment variable is required!")
        return
    
    # Initialize database
    init_db()
    
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("shop", shop))
    application.add_handler(CommandHandler("admin", admin_panel))
    application.add_handler(CommandHandler("my_orders", my_orders))
    
    # Callback query handlers
    application.add_handler(CallbackQueryHandler(view_product, pattern="^view_product_"))
    application.add_handler(CallbackQueryHandler(buy_product, pattern="^buy_"))
    application.add_handler(CallbackQueryHandler(confirm_payment, pattern="^confirm_payment_"))
    application.add_handler(CallbackQueryHandler(admin_view_orders, pattern="^admin_view_orders$"))
    application.add_handler(CallbackQueryHandler(admin_approve_order, pattern="^admin_approve_"))
    application.add_handler(CallbackQueryHandler(admin_back, pattern="^admin_back$"))
    application.add_handler(CallbackQueryHandler(back_to_shop, pattern="^back_to_shop$"))
    application.add_handler(CallbackQueryHandler(admin_panel, pattern="^admin_add_product$|^admin_manage_products$"))
    
    # Start bot
    if os.getenv('RENDER'):  # Running on Render
        logger.info("Starting bot on Render...")
        application.run_webhook(
            listen="0.0.0.0",
            port=int(os.getenv('PORT', 8443)),
            url_path=BOT_TOKEN,
            webhook_url=os.getenv('WEBHOOK_URL', '') + BOT_TOKEN
        )
    else:  # Running locally
        logger.info("Starting bot with polling...")
        application.run_polling()

if __name__ == '__main__':
    main()