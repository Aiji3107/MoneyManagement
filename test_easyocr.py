"""Test EasyOCR with BCA PDF - save output to file"""
import pdfplumber
import os
import easyocr

# Initialize EasyOCR with English and Indonesian
print("Loading EasyOCR model...")
reader = easyocr.Reader(['en', 'id'], gpu=False, verbose=False)

# Find BCA PDF
pdf_files = [f for f in os.listdir('.') if 'MutasiBCA' in f and f.endswith('.pdf')]

if pdf_files:
    pdf_file = pdf_files[0]
    print(f"Testing: {pdf_file}")
    
    with pdfplumber.open(pdf_file) as pdf:
        page = pdf.pages[0]
        
        # Get page as image
        img = page.to_image(resolution=300)
        
        # Save temp image
        temp_img = 'temp_page.png'
        img.save(temp_img)
        
        # OCR with EasyOCR
        print("Running OCR...")
        results = reader.readtext(temp_img)
        
        # Save results to file
        with open('easyocr_output.txt', 'w', encoding='utf-8') as f:
            for (bbox, text, confidence) in results:
                f.write(f"[{confidence:.2f}] {text}\n")
            f.write(f"\nTotal: {len(results)} text blocks")
        
        print(f"Results saved to easyocr_output.txt")
        print(f"Total text blocks: {len(results)}")
        
        # Clean up
        os.remove(temp_img)
else:
    print("No BCA PDF files found")
