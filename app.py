"""
Money Management API

Flask backend for the Money Management mobile web app.
Handles PDF uploads, parsing, and transaction management.
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import json
from werkzeug.utils import secure_filename

import database
from parsers.bri_parser import parse_bri_pdf_to_db_format
from parsers.blu_parser import parse_blu_pdf_to_db_format
from parsers.bca_parser import parse_bca_pdf_to_db_format

app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)

# Configuration
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
ALLOWED_EXTENSIONS = {'pdf'}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def detect_bank(filename):
    """Detect bank type from filename."""
    filename_lower = filename.lower()
    if 'brimo' in filename_lower or 'bri' in filename_lower:
        return 'BRI'
    elif 'bluaccount' in filename_lower or 'blu' in filename_lower:
        return 'Blu'
    elif 'mutasibca' in filename_lower or 'bca' in filename_lower:
        return 'BCA'
    return None

# ========================
# Static File Serving
# ========================

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/css/<path:path>')
def send_css(path):
    return send_from_directory('static/css', path)

@app.route('/js/<path:path>')
def send_js(path):
    return send_from_directory('static/js', path)

# ========================
# API Endpoints
# ========================

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Upload and parse PDF file."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Only PDF files are allowed'}), 400
    
    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    
    # Detect bank and parse
    bank = detect_bank(filename)
    
    if not bank:
        # Try to detect from request parameter
        bank = request.form.get('bank', 'Unknown')
    
    try:
        if bank == 'BRI':
            transactions = parse_bri_pdf_to_db_format(filepath)
        elif bank == 'Blu':
            transactions = parse_blu_pdf_to_db_format(filepath)
        elif bank == 'BCA':
            result = parse_bca_pdf_to_db_format(filepath)
            if isinstance(result, dict) and 'error' in result:
                return jsonify({
                    'warning': f"BCA OCR not available: {result['error']}",
                    'transactions_added': 0,
                    'bank': bank
                }), 200
            transactions = result
        else:
            return jsonify({'error': f'Unknown bank format: {bank}'}), 400
        
        # Add to database
        if transactions:
            count = database.add_transactions_batch(transactions)
            return jsonify({
                'success': True,
                'transactions_added': count,
                'bank': bank,
                'filename': filename
            })
        else:
            return jsonify({
                'warning': 'No transactions found in file',
                'transactions_added': 0,
                'bank': bank
            })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
    finally:
        # Clean up uploaded file
        if os.path.exists(filepath):
            os.remove(filepath)

@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    """Get all transactions with optional filters."""
    limit = request.args.get('limit', 100, type=int)
    offset = request.args.get('offset', 0, type=int)
    bank = request.args.get('bank')
    category = request.args.get('category')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    transactions = database.get_all_transactions(
        limit=limit,
        offset=offset,
        bank=bank,
        category=category,
        start_date=start_date,
        end_date=end_date
    )
    
    return jsonify({
        'transactions': transactions,
        'count': len(transactions),
        'offset': offset,
        'limit': limit
    })

@app.route('/api/transactions', methods=['POST'])
def create_transaction():
    """Create a new transaction manually."""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Required fields
    required = ['date', 'description', 'amount', 'type']
    for field in required:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400
    
    # Parse data
    date = data['date']
    description = data['description']
    amount = float(data['amount'])
    tx_type = data['type']  # 'income' or 'expense'
    category = data.get('category', 'Uncategorized')
    bank = data.get('bank', 'Manual')
    time = data.get('time')
    
    # Set debit/credit based on type
    if tx_type == 'expense':
        debit = amount
        credit = 0
    else:
        debit = 0
        credit = amount
    
    # Add to database
    transaction_id = database.add_transaction(
        bank=bank,
        date=date,
        time=time,
        description=description,
        debit=debit,
        credit=credit,
        balance=0,
        category=category
    )
    
    return jsonify({
        'success': True,
        'id': transaction_id,
        'message': 'Transaction added successfully'
    })

@app.route('/api/transactions/<int:transaction_id>', methods=['GET'])
def get_transaction(transaction_id):
    """Get a single transaction."""
    transaction = database.get_transaction_by_id(transaction_id)
    if transaction:
        return jsonify(transaction)
    return jsonify({'error': 'Transaction not found'}), 404

@app.route('/api/transactions/<int:transaction_id>', methods=['PUT'])
def update_transaction(transaction_id):
    """Update transaction category."""
    data = request.get_json()
    if not data or 'category' not in data:
        return jsonify({'error': 'Category required'}), 400
    
    database.update_transaction_category(transaction_id, data['category'])
    return jsonify({'success': True})

@app.route('/api/transactions/<int:transaction_id>', methods=['DELETE'])
def delete_transaction(transaction_id):
    """Delete a transaction."""
    if database.delete_transaction(transaction_id):
        return jsonify({'success': True})
    return jsonify({'error': 'Transaction not found'}), 404

@app.route('/api/summary', methods=['GET'])
def get_summary():
    """Get spending summary and analytics."""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    summary = database.get_summary(start_date=start_date, end_date=end_date)
    return jsonify(summary)

@app.route('/api/categories', methods=['GET'])
def get_categories():
    """Get all categories."""
    categories = database.get_categories()
    return jsonify({'categories': categories})

if __name__ == '__main__':
    print("Money Management API started!")
    print("Open http://127.0.0.1:3000 in your browser")
    app.run(host='127.0.0.1', port=3000, debug=True)
