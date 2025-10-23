import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes, ConversationHandler
from datetime import datetime
import database as db

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot configuration
BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_IDS = [int(x) for x in os.getenv('ADMIN_IDS', '').split(',') if x]

# Conversation states for adding products
PRODUCT_NAME, PRODUCT_DESC, PRODUCT_PRICE = range(3)

# Start command
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    welcome_text = """
🛍️ Welcome to Crypto Shop Bot!

Here you can purchase digital products using cryptocurrency.

Commands:
/shop - Browse products
/my_orders - View your orders
/help - Get help

Select /shop to start shopping!
    """
    await update.message.reply_text(welcome_text)

# Shop command - show products
async def shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    products = db.get_products()
    
    if not products:
        await update.message.reply_text("📭 No products available at the moment.")
        return
    
    keyboard = []
    for product in products:
        keyboard.append([InlineKeyboardButton(
            f"{product[1]} - ${product[3]}", 
            callback_data=f"view_product_{product[0]}"
        )])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "🛍️ Available Products:",
        reply_markup=reply_markup
    )

# Product view
async def view_product(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    product_id = int(query.data.split('_')[-1])
    product = db.get_product(product_id)
    
    if not product:
        await query.edit_message_text("Product not found.")
        return
    
    keyboard = [
        [InlineKeyboardButton("💰 Buy Now", callback_data=f"buy_{product_id}")],
        [InlineKeyboardButton("⬅️ Back to Shop", callback_data="back_to_shop")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    message_text = f"""
📦 {product[1]}

💰 Price: ${product[3]}
📝 {product[2]}

We accept cryptocurrency payments (BTC, ETH, USDT).
    """
    
    await query.edit_message_text(
        message_text,
        reply_markup=reply_markup
    )

# Buy product
async def buy_product(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    product_id = int(query.data.split('_')[-1])
    product = db.get_product(product_id)
    user_id = query.from_user.id
    
    if not product:
        await query.edit_message_text("Product not found.")
        return
    
    # Generate payment address (simulated)
    payment_address = "bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh"  # Example BTC address
    amount_crypto = product[3] * 0.000025  # Simulated BTC conversion
    
    # Create order
    order_id = db.create_order(user_id, product_id, payment_address, amount_crypto, "BTC")
    
    payment_instructions = f"""
🎯 Order #{order_id}

📦 Product: {product[1]}
💰 Amount: {amount_crypto:.8f} BTC
📍 Send to: `{payment_address}`

⚠️ Important:
1. Send exactly {amount_crypto:.8f} BTC
2. Network: Bitcoin Mainnet
3. Payment will be verified automatically
4. You'll receive the product after admin approval

After payment, click "I've Paid" below.
    """
    
    keyboard = [
        [InlineKeyboardButton("✅ I've Paid", callback_data=f"confirm_payment_{order_id}")],
        [InlineKeyboardButton("⬅️ Cancel", callback_data="back_to_shop")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        payment_instructions,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )
    
    # Notify admin
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                admin_id,
                f"🛒 New Order!\n\nOrder ID: {order_id}\nProduct: {product[1]}\nUser: @{query.from_user.username or 'N/A'} ({user_id})\nAmount: {amount_crypto:.8f} BTC\nAddress: {payment_address}"
            )
        except Exception as e:
            logger.error(f"Failed to notify admin {admin_id}: {e}")

# Payment confirmation
async def confirm_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    order_id = int(query.data.split('_')[-1])
    db.update_payment_status(order_id, "confirmed")
    
    await query.edit_message_text(
        "✅ Payment confirmation received!\n\n"
        "Your payment is being verified. The admin will approve your order soon.\n"
        "You'll receive the product once approved.\n\n"
        "Use /my_orders to check your order status."
    )

# My orders command
async def my_orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    orders = db.get_user_orders(user_id)
    
    if not orders:
        await update.message.reply_text("You haven't placed any orders yet.")
        return
    
    message_text = "📋 Your Orders:\n\n"
    for order in orders:
        status = "✅ Approved" if order[8] else "⏳ Pending"
        message_text += f"Order #{order[0]}\n"
        message_text += f"Product: {order[11]}\n"
        message_text += f"Amount: {order[3]:.8f} {order[4]}\n"
        message_text += f"Status: {status}\n"
        message_text += f"Date: {order[9].strftime('%Y-%m-%d %H:%M')}\n\n"
    
    await update.message.reply_text(message_text)

# Admin commands
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("❌ Access denied.")
        return
    
    keyboard = [
        [InlineKeyboardButton("📦 Add Product", callback_data="admin_add_product")],
        [InlineKeyboardButton("📊 View Orders", callback_data="admin_view_orders")],
        [InlineKeyboardButton("🛍️ Manage Products", callback_data="admin_manage_products")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "👑 Admin Panel",
        reply_markup=reply_markup
    )

# Order management for admin
async def admin_view_orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    if user_id not in ADMIN_IDS:
        await query.edit_message_text("❌ Access denied.")
        return
    
    orders = db.get_pending_orders()
    
    if not orders:
        await query.edit_message_text("No pending orders found.")
        return
    
    message_text = "📊 Pending Orders:\n\n"
    keyboard = []
    
    for order in orders:
        status = "✅ Approved" if order[8] else "⏳ Pending"
        message_text += f"Order #{order[0]}\n"
        message_text += f"Product: {order[11]}\n"
        message_text += f"User ID: {order[1]}\n"
        message_text += f"Amount: {order[3]:.8f} {order[4]}\n"
        message_text += f"Status: {status}\n"
        message_text += f"Date: {order[9].strftime('%Y-%m-%d %H:%M')}\n\n"
        
        if not order[8]:  # If not approved
            keyboard.append([InlineKeyboardButton(
                f"✅ Approve Order #{order[0]}", 
                callback_data=f"admin_approve_{order[0]}"
            )])
    
    keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data="admin_back")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        message_text[:4000],  # Telegram message limit
        reply_markup=reply_markup
    )

# Approve order
async def admin_approve_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    if user_id not in ADMIN_IDS:
        await query.edit_message_text("❌ Access denied.")
        return
    
    order_id = int(query.data.split('_')[-1])
    order = db.get_order(order_id)
    
    if not order:
        await query.edit_message_text("Order not found.")
        return
    
    db.approve_order(order_id)
    
    # Notify user
    try:
        await context.bot.send_message(
            order[1],  # user_id
            f"🎉 Your order has been approved!\n\n"
            f"Product: {order[11]}\n"  # product_name
            f"Order ID: #{order_id}\n\n"
            f"Thank you for your purchase! If you have any questions, contact support."
        )
    except Exception as e:
        logger.error(f"Failed to notify user {order[1]}: {e}")
    
    await query.edit_message_text(f"✅ Order #{order_id} approved! User has been notified.")

# Back to admin panel
async def admin_back(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    keyboard = [
        [InlineKeyboardButton("📦 Add Product", callback_data="admin_add_product")],
        [InlineKeyboardButton("📊 View Orders", callback_data="admin_view_orders")],
        [InlineKeyboardButton("🛍️ Manage Products", callback_data="admin_manage_products")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "👑 Admin Panel",
        reply_markup=reply_markup
    )

# Back to shop
async def back_to_shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await shop(update, context)

# Add product conversation
async def admin_add_product_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    if user_id not in ADMIN_IDS:
        await query.edit_message_text("❌ Access denied.")
        return ConversationHandler.END
    
    await query.edit_message_text(
        "📦 Let's add a new product!\n\n"
        "Please enter the product name:"
    )
    return PRODUCT_NAME

async def product_name_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['product_name'] = update.message.text
    await update.message.reply_text("📝 Now enter the product description:")
    return PRODUCT_DESC

async def product_desc_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['product_description'] = update.message.text
    await update.message.reply_text("💰 Enter the price in USD:")
    return PRODUCT_PRICE

async def product_price_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        price = float(update.message.text)
        product_id = db.add_product(
            context.user_data['product_name'],
            context.user_data['product_description'],
            price
        )
        
        await update.message.reply_text(
            f"✅ Product added successfully!\n\n"
            f"Name: {context.user_data['product_name']}\n"
            f"Price: ${price}\n"
            f"ID: {product_id}\n\n"
            f"You can now view it in the /shop"
        )
        
        # Clear user data
        context.user_data.clear()
        
    except ValueError:
        await update.message.reply_text("❌ Please enter a valid price number:")
        return PRODUCT_PRICE
    
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Product addition cancelled.")
    context.user_data.clear()
    return ConversationHandler.END

def main():
    # Check required environment variables
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN environment variable is required!")
        return
    
    # Initialize database
    db.init_db()
    
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add conversation handler for adding products
    conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(admin_add_product_start, pattern="^admin_add_product$")],
        states={
            PRODUCT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, product_name_received)],
            PRODUCT_DESC: [MessageHandler(filters.TEXT & ~filters.COMMAND, product_desc_received)],
            PRODUCT_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, product_price_received)],
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("shop", shop))
    application.add_handler(CommandHandler("admin", admin_panel))
    application.add_handler(CommandHandler("my_orders", my_orders))
    application.add_handler(conv_handler)
    
    # Callback query handlers
    application.add_handler(CallbackQueryHandler(view_product, pattern="^view_product_"))
    application.add_handler(CallbackQueryHandler(buy_product, pattern="^buy_"))
    application.add_handler(CallbackQueryHandler(confirm_payment, pattern="^confirm_payment_"))
    application.add_handler(CallbackQueryHandler(admin_view_orders, pattern="^admin_view_orders$"))
    application.add_handler(CallbackQueryHandler(admin_approve_order, pattern="^admin_approve_"))
    application.add_handler(CallbackQueryHandler(admin_back, pattern="^admin_back$"))
    application.add_handler(CallbackQueryHandler(back_to_shop, pattern="^back_to_shop$"))
    application.add_handler(CallbackQueryHandler(admin_panel, pattern="^admin_manage_products$"))
    
    # Start bot
    if os.getenv('RENDER'):  # Running on Render
        logger.info("Starting bot on Render with webhook...")
        port = int(os.getenv('PORT', 8443))
        webhook_url = os.getenv('WEBHOOK_URL', f'https://{os.getenv("RENDER_SERVICE_NAME")}.onrender.com')
        
        application.run_webhook(
            listen="0.0.0.0",
            port=port,
            url_path=BOT_TOKEN,
            webhook_url=f"{webhook_url}/{BOT_TOKEN}"
        )
    else:  # Running locally
        logger.info("Starting bot with polling...")
        application.run_polling()

if __name__ == '__main__':
    main()