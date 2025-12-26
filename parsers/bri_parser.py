"""
BRI (BRImo) PDF Statement Parser

Parses e-Statement PDF files from Bank BRI (BRImo app).
Format: Text-based PDF with structured transaction table.
"""

import pdfplumber
import re
from datetime import datetime

# Category keywords for auto-categorization
CATEGORY_KEYWORDS = {
    'Food & Dining': ['makan', 'resto', 'cafe', 'coffee', 'food', 'bakery', 'warteg', 'warung'],
    'Transportation': ['grab', 'gojek', 'ojol', 'taxi', 'parkir', 'bensin', 'pertamina', 'shell'],
    'Shopping': ['tokopedia', 'shopee', 'lazada', 'blibli', 'bukalapak', 'toko'],
    'Bills & Utilities': ['pln', 'listrik', 'pdam', 'air', 'telkom', 'indihome', 'wifi'],
    'Entertainment': ['netflix', 'spotify', 'youtube', 'game', 'bioskop', 'cinema'],
    'Transfer': ['transfer', 'bi-fast', 'from', 'to'],
    'Top Up': ['top up', 'topup', 'brizzi', 'ovo', 'gopay', 'dana', 'shopeepay', 'pulsa'],
    'Income': ['gaji', 'salary', 'bonus', 'cashback'],
}

def categorize_transaction(description):
    """Auto-categorize transaction based on description keywords."""
    desc_lower = description.lower()
    
    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in desc_lower:
                return category
    
    return 'Uncategorized'

def parse_amount(amount_str):
    """Parse amount string to float."""
    if not amount_str or amount_str.strip() == '':
        return 0.0
    
    # Remove currency symbols and formatting
    cleaned = amount_str.replace(',', '').replace('.', '').strip()
    
    # Handle Indonesian format (dot as thousand separator)
    if '.' in amount_str and ',' not in amount_str:
        # Check if last segment is decimal
        parts = amount_str.split('.')
        if len(parts[-1]) == 2:  # Likely decimal
            cleaned = amount_str.replace('.', '', len(parts) - 2).replace('.', '.')
        else:
            cleaned = amount_str.replace('.', '')
    
    # Handle format like "14,900.00"
    if ',' in amount_str and '.' in amount_str:
        cleaned = amount_str.replace(',', '')
    
    try:
        return float(cleaned)
    except ValueError:
        return 0.0

def parse_bri_pdf(file_path):
    """
    Parse BRI e-Statement PDF.
    
    Returns:
        list: List of transaction dictionaries with fields:
              bank, date, time, description, debit, credit, balance, category, raw_data
    """
    transactions = []
    
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue
            
            lines = text.split('\n')
            
            for line in lines:
                # Match BRI transaction line pattern
                # Format: DD/MM/YY HH:MM:SS Description TellerID Debit Credit Balance
                match = re.match(
                    r'(\d{2}/\d{2}/\d{2})\s+(\d{2}:\d{2}:\d{2})\s+(.+?)\s+(\d{7})\s+([\d,\.]+)\s+([\d,\.]+)\s+([\d,\.]+)',
                    line
                )
                
                if match:
                    date_str = match.group(1)
                    time_str = match.group(2)
                    description = match.group(3).strip()
                    # teller_id = match.group(4)  # Not used
                    debit = parse_amount(match.group(5))
                    credit = parse_amount(match.group(6))
                    balance = parse_amount(match.group(7))
                    
                    # Convert date to standard format
                    try:
                        date_obj = datetime.strptime(date_str, '%d/%m/%y')
                        date_formatted = date_obj.strftime('%Y-%m-%d')
                    except ValueError:
                        date_formatted = date_str
                    
                    category = categorize_transaction(description)
                    
                    transactions.append({
                        'bank': 'BRI',
                        'date': date_formatted,
                        'time': time_str,
                        'description': description,
                        'debit': debit,
                        'credit': credit,
                        'balance': balance,
                        'category': category,
                        'raw_data': line
                    })
    
    return transactions

def parse_bri_pdf_to_db_format(file_path):
    """
    Parse BRI PDF and return data in format ready for database insertion.
    
    Returns:
        list: List of tuples (bank, date, time, description, category, debit, credit, balance, raw_data)
    """
    transactions = parse_bri_pdf(file_path)
    return [
        (t['bank'], t['date'], t['time'], t['description'], t['category'], 
         t['debit'], t['credit'], t['balance'], t['raw_data'])
        for t in transactions
    ]

if __name__ == '__main__':
    # Test with sample file
    import os
    import json
    
    sample_files = [f for f in os.listdir('.') if 'BRImo' in f and f.endswith('.pdf')]
    
    if sample_files:
        print(f"Testing with: {sample_files[0]}")
        transactions = parse_bri_pdf(sample_files[0])
        print(f"Found {len(transactions)} transactions")
        for t in transactions[:5]:
            print(json.dumps(t, indent=2, ensure_ascii=False))
