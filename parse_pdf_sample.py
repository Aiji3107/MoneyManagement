import pdfplumber
import os
import json

# Get all PDF files in the directory
pdf_files = sorted([f for f in os.listdir('.') if f.endswith('.pdf')])

results = {}

for pdf_file in pdf_files:
    try:
        with pdfplumber.open(pdf_file) as pdf:
            page = pdf.pages[0]
            text = page.extract_text() or ""
            tables = page.extract_tables() or []
            
            results[pdf_file] = {
                "total_pages": len(pdf.pages),
                "text_preview": text[:3000],
                "tables": [table[:15] for table in tables[:2]]
            }
    except Exception as e:
        results[pdf_file] = {"error": str(e)}

# Save to JSON
with open('pdf_analysis.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("Analysis saved to pdf_analysis.json")
