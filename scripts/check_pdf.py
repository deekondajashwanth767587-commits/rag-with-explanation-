
import fitz
import os

pdf_path = "book_data/anatomy-and-physiology-2e_-_WEB.pdf"

if not os.path.exists(pdf_path):
    print("PDF not found. Check your file path.")
    exit()

doc = fitz.open(pdf_path)

print("PDF information")
print("----------------------")
print("Total pages:", len(doc))
print("Metadata:", doc.metadata)

for i in range(min(5, len(doc))):
    page = doc[i]
    text = page.get_text("text")

    print(f"\nPAGE {i + 1}")
    print("Extracted characters:", len(text))
    print(text[:1000])

doc.close()
