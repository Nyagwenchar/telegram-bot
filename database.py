import os
import psycopg2
from psycopg2.extras import RealDictCursor
import urllib.parse as urlparse
import logging

logger = logging.getLogger(__name__)

def get_db_connection():
    """Get database connection - PostgreSQL on Render, SQLite fallback for local dev"""
    if os.getenv('DATABASE_URL'):
        # Parse DATABASE_URL for PostgreSQL (Render)
        url = urlparse.urlparse(os.getenv('DATABASE_URL'))
        
        conn = psycopg2.connect(
            dbname=url.path[1:],
            user=url.username,
            password=url.password,
            host=url.hostname,
            port=url.port,
            sslmode='require'
        )
        return conn
    else:
        # Fallback to SQLite for local development
        import sqlite3
        return sqlite3.connect('local_dev.db')

def init_db():
    """Initialize database tables"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Products table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id SERIAL PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                description TEXT,
                price_usd DECIMAL(10,2),
                price_crypto DECIMAL(15,8),
                crypto_currency VARCHAR(20) DEFAULT 'BTC',
                images TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT TRUE
            )
        ''')
        
        # Orders table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id SERIAL PRIMARY KEY,
                user_id BIGINT,
                product_id INTEGER REFERENCES products(id),
                amount_crypto DECIMAL(15,8),
                currency VARCHAR(20),
                payment_address TEXT,
                payment_status VARCHAR(50) DEFAULT 'pending',
                tx_hash TEXT,
                admin_approved BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP
            )
        ''')
        
        # Check if we have any products
        cursor.execute("SELECT COUNT(*) FROM products")
        count = cursor.fetchone()[0]
        
        if count == 0:
            # Insert sample products
            sample_products = [
                ('Digital Art Pack', 'Beautiful digital artwork collection', 25.0),
                ('E-book Bundle', 'Collection of programming e-books', 15.0),
                ('Software License', 'Premium software license key', 50.0),
                ('VIP Membership', 'Exclusive content and features', 9.99)
            ]
            
            for name, desc, price in sample_products:
                cursor.execute(
                    "INSERT INTO products (name, description, price_usd) VALUES (%s, %s, %s)",
                    (name, desc, price)
                )
            
            logger.info("Sample products inserted")
        
        conn.commit()
        logger.info("Database initialized successfully")
        
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        conn.rollback()
    finally:
        conn.close()

# Database operations for products
def get_products():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE is_active = TRUE ORDER BY id")
    products = cursor.fetchall()
    conn.close()
    return products

def get_product(product_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
    product = cursor.fetchone()
    conn.close()
    return product

def add_product(name, description, price_usd, images=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO products (name, description, price_usd, images) VALUES (%s, %s, %s, %s) RETURNING id",
        (name, description, price_usd, images)
    )
    product_id = cursor.fetchone()[0]
    conn.commit()
    conn.close()
    return product_id

# Database operations for orders
def create_order(user_id, product_id, payment_address, amount_crypto, currency):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        '''INSERT INTO orders (user_id, product_id, payment_address, amount_crypto, currency) 
           VALUES (%s, %s, %s, %s, %s) RETURNING id''',
        (user_id, product_id, payment_address, amount_crypto, currency)
    )
    order_id = cursor.fetchone()[0]
    conn.commit()
    conn.close()
    return order_id

def get_order(order_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT o.*, p.name as product_name 
        FROM orders o 
        JOIN products p ON o.product_id = p.id 
        WHERE o.id = %s
    ''', (order_id,))
    order = cursor.fetchone()
    conn.close()
    return order

def get_user_orders(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT o.*, p.name as product_name 
        FROM orders o 
        JOIN products p ON o.product_id = p.id 
        WHERE o.user_id = %s 
        ORDER BY o.created_at DESC
    ''', (user_id,))
    orders = cursor.fetchall()
    conn.close()
    return orders

def get_pending_orders():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT o.*, p.name as product_name 
        FROM orders o 
        JOIN products p ON o.product_id = p.id 
        WHERE o.admin_approved = FALSE 
        ORDER BY o.created_at DESC
    ''')
    orders = cursor.fetchall()
    conn.close()
    return orders

def approve_order(order_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE orders SET admin_approved = TRUE, completed_at = CURRENT_TIMESTAMP WHERE id = %s",
        (order_id,)
    )
    conn.commit()
    conn.close()

def update_payment_status(order_id, status, tx_hash=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE orders SET payment_status = %s, tx_hash = %s WHERE id = %s",
        (status, tx_hash, order_id)
    )
    conn.commit()
    conn.close()