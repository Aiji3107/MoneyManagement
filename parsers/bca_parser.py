"""
BCA Mutasi PDF Statement Parser (Image-based with EasyOCR)

Parses Mutasi Rekening PDF files from BCA.
Format: Image-based PDF requiring ML-based OCR processing.
Uses EasyOCR (deep learning) for better accuracy than Tesseract.
"""

import pdfplumber
import re
from datetime import datetime
import os
import sys

# Try to import EasyOCR
try:
    import easyocr
    EASYOCR_AVAILABLE = True
except ImportError:
    EASYOCR_AVAILABLE = False

# Global reader instance (loaded once)
_reader = None

def get_reader():
    """Get or create EasyOCR reader (singleton pattern)."""
    global _reader
    if _reader is None and EASYOCR_AVAILABLE:
        _reader = easyocr.Reader(['en', 'id'], gpu=False, verbose=False)
    return _reader

# Category keywords for auto-categorization
CATEGORY_KEYWORDS = {
    'Food & Dining': ['makan', 'resto', 'cafe', 'coffee', 'food', 'bakery', 'kfc', 'mcd', 'pizza', 'gofood', 'grabfood'],
    'Transportation': ['grab', 'gojek', 'taxi', 'parkir', 'bensin', 'pertamina', 'shell', 'spbu'],
    'Shopping': ['tokopedia', 'shopee', 'lazada', 'blibli', 'bukalapak', 'alfamart', 'indomaret'],
    'Bills & Utilities': ['pln', 'listrik', 'pdam', 'telkom', 'indihome', 'wifi', 'bpjs'],
    'Entertainment': ['netflix', 'spotify', 'youtube', 'game', 'bioskop', 'steam'],
    'Transfer': ['trsf', 'transfer', 'switching', 'e-banking', 'flip', 'bifast', 'flazz'],
    'Top Up': ['top up', 'topup', 'ovo', 'gopay', 'dana', 'shopeepay', 'linkaja'],
    'Income': ['gaji', 'salary', 'bonus', 'bunga', 'interest'],
    'ATM': ['tarik tunai', 'atm', 'setor', 'setoran', 'tunai'],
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
    """Parse BCA amount string to float."""
    if not amount_str or amount_str.strip() == '':
        return 0.0
    
    # Clean up common OCR artifacts
    cleaned = amount_str.strip()
    cleaned = cleaned.replace(',', '').replace('.', '')
    cleaned = re.sub(r'[^\d]', '', cleaned)
    
    # BCA shows amounts in format like "20,500.00" which becomes "2050000" after cleaning
    # We need to divide by 100 if there were decimal places
    if '.' in amount_str and len(amount_str.split('.')[-1]) == 2:
        try:
            return float(cleaned) / 100
        except ValueError:
            return 0.0
    
    try:
        return float(cleaned) if cleaned else 0.0
    except ValueError:
        return 0.0

def parse_bca_with_easyocr(file_path):
    """
    Parse BCA Mutasi PDF using EasyOCR (ML-based OCR).
    """
    if not EASYOCR_AVAILABLE:
        return {'error': 'EasyOCR not available. Install with: pip install easyocr', 'transactions': []}
    
    reader = get_reader()
    if reader is None:
        return {'error': 'Failed to initialize EasyOCR reader', 'transactions': []}
    
    transactions = []
    
    try:
        with pdfplumber.open(file_path) as pdf:
            for page_num, page in enumerate(pdf.pages):
                try:
                    # Convert page to high-res image
                    img = page.to_image(resolution=300)
                    
                    # Save temp image
                    temp_img = f'temp_bca_page_{page_num}.png'
                    img.save(temp_img)
                    
                    # Run EasyOCR
                    results = reader.readtext(temp_img)
                    
                    # Clean up temp file
                    if os.path.exists(temp_img):
                        os.remove(temp_img)
                    
                    # Process OCR results
                    current_year = datetime.now().year
                    
                    # Group text by approximate Y position to form lines
                    lines = []
                    current_line = []
                    last_y = None
                    
                    for (bbox, text, confidence) in sorted(results, key=lambda x: (x[0][0][1], x[0][0][0])):
                        y_pos = bbox[0][1]
                        
                        if last_y is None or abs(y_pos - last_y) < 20:
                            current_line.append((text, confidence, bbox[0][0]))
                        else:
                            if current_line:
                                # Sort by X position and join
                                current_line.sort(key=lambda x: x[2])
                                line_text = ' '.join([t[0] for t in current_line])
                                avg_conf = sum([t[1] for t in current_line]) / len(current_line)
                                lines.append((line_text, avg_conf))
                            current_line = [(text, confidence, bbox[0][0])]
                        
                        last_y = y_pos
                    
                    # Don't forget last line
                    if current_line:
                        current_line.sort(key=lambda x: x[2])
                        line_text = ' '.join([t[0] for t in current_line])
                        avg_conf = sum([t[1] for t in current_line]) / len(current_line)
                        lines.append((line_text, avg_conf))
                    
                    # Parse transactions from lines
                    for line_text, confidence in lines:
                        # Skip low confidence lines
                        if confidence < 0.5:
                            continue
                        
                        # Look for date pattern: DD/MM or DD/MM/YY
                        date_match = re.search(r'(\d{2})/(\d{2})(?:/(\d{2,4}))?', line_text)
                        
                        if date_match:
                            day = date_match.group(1)
                            month = date_match.group(2)
                            year = date_match.group(3) or str(current_year)[-2:]
                            
                            if len(year) == 2:
                                year = '20' + year
                            
                            date_formatted = f"{year}-{month}-{day}"
                            
                            # Look for amount (number with commas/dots)
                            amount_matches = re.findall(r'[\d,]+\.?\d*', line_text)
                            amount = 0.0
                            for amt in amount_matches:
                                parsed = parse_amount(amt)
                                if parsed > 100:  # Minimum reasonable transaction
                                    amount = parsed
                                    break
                            
                            # Determine if debit or credit
                            is_debit = any(kw in line_text.upper() for kw in ['DB', 'DEBIT', 'TARIK', 'BAYAR', 'BELI'])
                            is_credit = any(kw in line_text.upper() for kw in ['CR', 'CREDIT', 'SETOR', 'TERIMA'])
                            
                            # Extract description
                            description = line_text
                            # Remove date from description
                            description = re.sub(r'\d{2}/\d{2}(?:/\d{2,4})?', '', description)
                            # Remove amounts
                            description = re.sub(r'[\d,]+\.\d{2}', '', description)
                            description = re.sub(r'\b(DB|CR|DEBIT|CREDIT)\b', '', description, flags=re.IGNORECASE)
                            description = ' '.join(description.split()).strip()
                            
                            # Skip header/metadata lines
                            skip_keywords = ['mutasi', 'rekening', 'periode', 'halaman', 'cabang', 'saldo']
                            if any(kw in description.lower() for kw in skip_keywords):
                                continue
                            
                            if not description or len(description) < 3 or amount == 0:
                                continue
                            
                            debit = amount if is_debit or (not is_credit) else 0
                            credit = amount if is_credit else 0
                            
                            category = categorize_transaction(description)
                            
                            transactions.append({
                                'bank': 'BCA',
                                'date': date_formatted,
                                'time': None,
                                'description': description[:100],  # Limit length
                                'debit': debit,
                                'credit': credit,
                                'balance': 0,
                                'category': category,
                                'raw_data': line_text[:200]
                            })
                
                except Exception as e:
                    print(f"Error processing page {page_num + 1}: {e}", file=sys.stderr)
                    continue
    
    except Exception as e:
        return {'error': str(e), 'transactions': []}
    
    return transactions

def parse_bca_pdf(file_path):
    """Parse BCA Mutasi PDF using EasyOCR."""
    return parse_bca_with_easyocr(file_path)

def parse_bca_pdf_to_db_format(file_path):
    """Parse BCA PDF and return data in format ready for database insertion."""
    result = parse_bca_pdf(file_path)
    
    if isinstance(result, dict) and 'error' in result:
        return result
    
    return [
        (t['bank'], t['date'], t['time'], t['description'], t['category'], 
         t['debit'], t['credit'], t['balance'], t['raw_data'])
        for t in result
    ]

if __name__ == '__main__':
    import json
    
    print(f"EasyOCR Available: {EASYOCR_AVAILABLE}")
    
    sample_files = [f for f in os.listdir('.') if 'MutasiBCA' in f and f.endswith('.pdf')]
    
    if sample_files:
        print(f"\nTesting with: {sample_files[0]}")
        print("Loading EasyOCR model (may take a moment)...")
        result = parse_bca_pdf(sample_files[0])
        
        if isinstance(result, dict) and 'error' in result:
            print(f"Error: {result['error']}")
        else:
            print(f"\nFound {len(result)} transactions:")
            for t in result[:10]:
                print(json.dumps(t, indent=2, ensure_ascii=False))
    else:
        print("No BCA Mutasi PDF files found")
