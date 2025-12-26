"""Test PaddleOCR with BCA PDF"""
import pdfplumber
import os

# Import PaddleOCR
from paddleocr import PaddleOCR

# Initialize PaddleOCR with English (simplified API)
ocr = PaddleOCR(use_angle_cls=True, lang='en')

# Find BCA PDF
pdf_files = [f for f in os.listdir('.') if 'MutasiBCA' in f and f.endswith('.pdf')]

if pdf_files:
    pdf_file = pdf_files[0]
    print(f"Testing: {pdf_file}")
    print("="*80)
    
    with pdfplumber.open(pdf_file) as pdf:
        page = pdf.pages[0]
        
        # Get page as image
        img = page.to_image(resolution=300)
        
        # Save temp image
        temp_img = 'temp_page.png'
        img.save(temp_img)
        
        # OCR with PaddleOCR
        result = ocr.ocr(temp_img, cls=True)
        
        print("PaddleOCR Results:")
        print("-"*80)
        
        all_text = []
        if result and result[0]:
            for line in result[0]:
                text = line[1][0]  # Get text
                confidence = line[1][1]  # Get confidence
                print(f"[{confidence:.2f}] {text}")
                all_text.append(text)
        
        print("-"*80)
        print(f"\nTotal lines detected: {len(all_text)}")
        
        # Clean up
        os.remove(temp_img)
else:
    print("No BCA PDF files found")
