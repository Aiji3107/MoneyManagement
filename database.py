import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'transactions.db')

def get_db():
    """Get database connection."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database tables."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bank TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT,
            description TEXT NOT NULL,
            category TEXT DEFAULT 'Uncategorized',
            debit REAL DEFAULT 0,
            credit REAL DEFAULT 0,
            balance REAL,
            raw_data TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            icon TEXT,
            color TEXT
        )
    ''')
    
    # Insert default categories
    default_categories = [
        ('Food & Dining', '🍔', '#FF6B6B'),
        ('Transportation', '🚗', '#4ECDC4'),
        ('Shopping', '🛒', '#45B7D1'),
        ('Bills & Utilities', '📱', '#96CEB4'),
        ('Entertainment', '🎬', '#FFEAA7'),
        ('Transfer', '💸', '#DDA0DD'),
        ('Top Up', '📲', '#98D8C8'),
        ('Income', '💰', '#7ED321'),
        ('Cashback', '🎁', '#F8B500'),
        ('Uncategorized', '❓', '#95A5A6'),
    ]
    
    for name, icon, color in default_categories:
        cursor.execute('''
            INSERT OR IGNORE INTO categories (name, icon, color) VALUES (?, ?, ?)
        ''', (name, icon, color))
    
    conn.commit()
    conn.close()

def add_transaction(bank, date, time, description, debit, credit, balance, category='Uncategorized', raw_data=None):
    """Add a new transaction."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO transactions (bank, date, time, description, category, debit, credit, balance, raw_data)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (bank, date, time, description, category, debit, credit, balance, raw_data))
    
    conn.commit()
    transaction_id = cursor.lastrowid
    conn.close()
    return transaction_id

def add_transactions_batch(transactions):
    """Add multiple transactions at once."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.executemany('''
        INSERT INTO transactions (bank, date, time, description, category, debit, credit, balance, raw_data)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', transactions)
    
    conn.commit()
    count = cursor.rowcount
    conn.close()
    return count

def get_all_transactions(limit=100, offset=0, bank=None, category=None, start_date=None, end_date=None):
    """Get all transactions with optional filters."""
    conn = get_db()
    cursor = conn.cursor()
    
    query = 'SELECT * FROM transactions WHERE 1=1'
    params = []
    
    if bank:
        query += ' AND bank = ?'
        params.append(bank)
    if category:
        query += ' AND category = ?'
        params.append(category)
    if start_date:
        query += ' AND date >= ?'
        params.append(start_date)
    if end_date:
        query += ' AND date <= ?'
        params.append(end_date)
    
    query += ' ORDER BY date DESC, time DESC LIMIT ? OFFSET ?'
    params.extend([limit, offset])
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]

def get_transaction_by_id(transaction_id):
    """Get a single transaction by ID."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM transactions WHERE id = ?', (transaction_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def update_transaction_category(transaction_id, category):
    """Update transaction category."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE transactions SET category = ? WHERE id = ?', (category, transaction_id))
    conn.commit()
    conn.close()

def delete_transaction(transaction_id):
    """Delete a transaction."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM transactions WHERE id = ?', (transaction_id,))
    conn.commit()
    affected = cursor.rowcount
    conn.close()
    return affected > 0

def get_summary(start_date=None, end_date=None):
    """Get spending summary and analytics."""
    conn = get_db()
    cursor = conn.cursor()
    
    query_params = []
    date_filter = ''
    
    if start_date:
        date_filter += ' AND date >= ?'
        query_params.append(start_date)
    if end_date:
        date_filter += ' AND date <= ?'
        query_params.append(end_date)
    
    # Total income and expenses
    cursor.execute(f'''
        SELECT 
            SUM(credit) as total_income,
            SUM(debit) as total_expense,
            COUNT(*) as total_transactions
        FROM transactions WHERE 1=1 {date_filter}
    ''', query_params)
    totals = dict(cursor.fetchone())
    
    # By category
    cursor.execute(f'''
        SELECT 
            category,
            SUM(debit) as total_expense,
            SUM(credit) as total_income,
            COUNT(*) as count
        FROM transactions WHERE 1=1 {date_filter}
        GROUP BY category
        ORDER BY total_expense DESC
    ''', query_params)
    by_category = [dict(row) for row in cursor.fetchall()]
    
    # By bank
    cursor.execute(f'''
        SELECT 
            bank,
            SUM(debit) as total_expense,
            SUM(credit) as total_income,
            COUNT(*) as count
        FROM transactions WHERE 1=1 {date_filter}
        GROUP BY bank
    ''', query_params)
    by_bank = [dict(row) for row in cursor.fetchall()]
    
    # Daily spending (last 30 days)
    cursor.execute(f'''
        SELECT 
            date,
            SUM(debit) as expense,
            SUM(credit) as income
        FROM transactions WHERE 1=1 {date_filter}
        GROUP BY date
        ORDER BY date DESC
        LIMIT 30
    ''', query_params)
    daily = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    
    return {
        'totals': totals,
        'by_category': by_category,
        'by_bank': by_bank,
        'daily': daily
    }

def get_categories():
    """Get all categories."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM categories ORDER BY name')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# Initialize database on import
init_db()
