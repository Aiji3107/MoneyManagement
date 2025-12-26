"""Test script to see what OCR returns for BCA PDF"""
import pdfplumber
import pytesseract
import os
import json

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

# Find BCA PDF
pdf_files = [f for f in os.listdir('.') if 'MutasiBCA' in f and f.endswith('.pdf')]

if pdf_files:
    pdf_file = pdf_files[0]
    print(f"Testing: {pdf_file}")
    
    with pdfplumber.open(pdf_file) as pdf:
        page = pdf.pages[0]
        
        # Get page as image
        img = page.to_image(resolution=300)
        pil_image = img.original
        
        # OCR
        text = pytesseract.image_to_string(pil_image, lang='eng')
        
        # Save to file
        with open('ocr_output.txt', 'w', encoding='utf-8') as f:
            f.write(text)
        
        print("OCR output saved to ocr_output.txt")
        print(f"Total characters: {len(text)}")
        print(f"Lines: {len(text.splitlines())}")
