"""
Blu (BCA Digital) PDF Statement Parser

Parses account statement PDF files from Blu by BCA Digital.
Format: Text-based PDF with transaction list.
"""

import pdfplumber
import re
from datetime import datetime

# Category keywords for auto-categorization
CATEGORY_KEYWORDS = {
    'Food & Dining': ['makan', 'resto', 'cafe', 'coffee', 'food', 'bakery', 'warteg', 'warung'],
    'Transportation': ['grab', 'gojek', 'ojol', 'taxi', 'parkir', 'bensin', 'pertamina', 'shell'],
    'Shopping': ['tokopedia', 'shopee', 'lazada', 'blibli', 'bukalapak', 'toko', 'beli online'],
    'Bills & Utilities': ['pln', 'listrik', 'pdam', 'air', 'telkom', 'indihome', 'wifi'],
    'Entertainment': ['netflix', 'spotify', 'youtube', 'game', 'bioskop', 'cinema'],
    'Transfer': ['transfer', 'dana masuk', 'dari', 'from', 'to'],
    'Top Up': ['top up', 'topup', 'pulsa'],
    'Income': ['gaji', 'salary', 'bonus', 'dana masuk', 'fliptech'],
    'Cashback': ['cashback', 'reward', 'promo'],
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
    """Parse Blu amount string to float."""
    if not amount_str or amount_str.strip() == '':
        return 0.0
    
    # Remove Rp prefix and formatting
    cleaned = amount_str.replace('Rp', '').replace('Rp.', '').strip()
    
    # Handle negative amounts (expenses)
    is_negative = cleaned.startswith('-') or cleaned.startswith('- ')
    cleaned = cleaned.lstrip('- ')
    
    # Remove thousand separators (Indonesian uses . as thousand separator)
    cleaned = cleaned.replace('.', '').replace(',', '.')
    
    try:
        value = float(cleaned)
        return -value if is_negative else value
    except ValueError:
        return 0.0

def parse_blu_pdf(file_path):
    """
    Parse Blu account statement PDF.
    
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
            i = 0
            
            while i < len(lines):
                line = lines[i].strip()
                
                # Match date pattern: DD Mon YYYY
                date_match = re.match(r'(\d{2})\s+(Dec|Nov|Oct|Sep|Aug|Jul|Jun|May|Apr|Mar|Feb|Jan)\s+(\d{4})', line)
                
                if date_match:
                    day = date_match.group(1)
                    month_str = date_match.group(2)
                    year = date_match.group(3)
                    
                    # Convert month abbreviation to number
                    months = {'Jan': '01', 'Feb': '02', 'Mar': '03', 'Apr': '04',
                             'May': '05', 'Jun': '06', 'Jul': '07', 'Aug': '08',
                             'Sep': '09', 'Oct': '10', 'Nov': '11', 'Dec': '12'}
                    month = months.get(month_str, '01')
                    date_formatted = f"{year}-{month}-{day}"
                    
                    # Extract description (rest of line after date)
                    rest_of_line = line[date_match.end():].strip()
                    description_parts = [rest_of_line]
                    
                    # Check next line for time pattern
                    time_str = None
                    if i + 1 < len(lines):
                        next_line = lines[i + 1].strip()
                        time_match = re.match(r'(\d{2}:\d{2})', next_line)
                        if time_match:
                            time_str = time_match.group(1)
                            description_parts.append(next_line[time_match.end():].strip())
                            i += 1
                    
                    # Look for amount pattern in next lines
                    amount = 0.0
                    balance = 0.0
                    
                    if i + 1 < len(lines):
                        amount_line = lines[i + 1].strip()
                        # Match amount patterns like "105.000,00" or "- 98.000,00"
                        amount_match = re.search(r'(-?\s*[\d\.]+,\d{2})', amount_line)
                        if amount_match:
                            amount = parse_amount(amount_match.group(1))
                            
                            # Check for balance
                            balance_match = re.search(r'([\d\.]+,\d{2})$', amount_line)
                            if balance_match and balance_match.group(1) != amount_match.group(1):
                                balance = parse_amount(balance_match.group(1))
                            i += 1
                    
                    # Determine if debit or credit
                    debit = abs(amount) if amount < 0 else 0
                    credit = amount if amount > 0 else 0
                    
                    description = ' '.join(filter(None, description_parts))
                    category = categorize_transaction(description)
                    
                    if description:  # Only add if we have a description
                        transactions.append({
                            'bank': 'Blu',
                            'date': date_formatted,
                            'time': time_str,
                            'description': description,
                            'debit': debit,
                            'credit': credit,
                            'balance': balance,
                            'category': category,
                            'raw_data': line
                        })
                
                i += 1
    
    return transactions

def parse_blu_pdf_alternative(file_path):
    """
    Alternative parser using regex patterns specific to Blu PDF format.
    """
    transactions = []
    
    with pdfplumber.open(file_path) as pdf:
        full_text = ''
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                full_text += text + '\n'
        
        # Pattern for Blu transactions
        # Format: DD Mon YYYY Description\nHH:MM\nDetails\nAmount Balance
        pattern = r'(\d{2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4})\s+(.+?)\n(\d{2}:\d{2})\n(.+?)\n(-?\s*[\d\.]+,\d{2})\s+([\d\.]+,\d{2})'
        
        matches = re.findall(pattern, full_text, re.MULTILINE)
        
        for match in matches:
            date_str = match[0]
            description = f"{match[1]} {match[3]}".strip()
            time_str = match[2]
            amount_str = match[4]
            balance_str = match[5]
            
            # Parse date
            try:
                date_obj = datetime.strptime(date_str, '%d %b %Y')
                date_formatted = date_obj.strftime('%Y-%m-%d')
            except ValueError:
                date_formatted = date_str
            
            amount = parse_amount(amount_str)
            balance = parse_amount(balance_str)
            
            debit = abs(amount) if amount < 0 or '-' in amount_str else 0
            credit = amount if amount > 0 and '-' not in amount_str else 0
            
            category = categorize_transaction(description)
            
            transactions.append({
                'bank': 'Blu',
                'date': date_formatted,
                'time': time_str,
                'description': description.replace('\n', ' ').strip(),
                'debit': debit,
                'credit': credit,
                'balance': balance,
                'category': category,
                'raw_data': f"{date_str} {description}"
            })
    
    return transactions

def parse_blu_pdf_to_db_format(file_path):
    """
    Parse Blu PDF and return data in format ready for database insertion.
    """
    transactions = parse_blu_pdf(file_path)
    if not transactions:
        transactions = parse_blu_pdf_alternative(file_path)
    
    return [
        (t['bank'], t['date'], t['time'], t['description'], t['category'], 
         t['debit'], t['credit'], t['balance'], t['raw_data'])
        for t in transactions
    ]

if __name__ == '__main__':
    # Test with sample file
    import os
    import json
    
    sample_files = [f for f in os.listdir('.') if 'bluAccount' in f and f.endswith('.pdf')]
    
    if sample_files:
        print(f"Testing with: {sample_files[0]}")
        transactions = parse_blu_pdf(sample_files[0])
        print(f"Found {len(transactions)} transactions")
        for t in transactions[:5]:
            print(json.dumps(t, indent=2, ensure_ascii=False))
