import pdfplumber
import json

# Check BCA PDF more thoroughly
pdf_file = "MutasiBCA_01122025-07122025.pdf"

with pdfplumber.open(pdf_file) as pdf:
    page = pdf.pages[0]
    
    result = {
        "page_width": page.width,
        "page_height": page.height,
        "has_text": bool(page.extract_text()),
        "chars_count": len(page.chars) if page.chars else 0,
        "images_count": len(page.images) if page.images else 0,
        "tables_count": len(page.find_tables()) if page.find_tables() else 0,
        "first_chars": page.chars[:5] if page.chars else [],
        "images_info": page.images[:3] if page.images else []
    }
    
    print(json.dumps(result, indent=2, default=str))
