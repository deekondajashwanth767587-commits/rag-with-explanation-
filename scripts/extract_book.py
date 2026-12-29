
import pymupdf
import os
import json
from tqdm import tqdm

# PDF location
pdf_path = "book_data/anatomy-and-physiology-2e_-_WEB.pdf"

# Output folder
output_folder = "extracted_data_from_book"
os.makedirs(output_folder, exist_ok=True)

# Output files
text_output = os.path.join(output_folder, "complete_book.txt")
json_output = os.path.join(output_folder, "pages.jsonl")

print("Starting PDF extraction...")

# Check whether PDF exists
if not os.path.exists(pdf_path):
    print("PDF not found:", os.path.abspath(pdf_path))
    raise SystemExit(1)

# Open PDF
doc = pymupdf.open(pdf_path)

print("Total pages:", len(doc))

total_characters = 0
empty_pages = 0

# Extract text from every page
with open(text_output, "w", encoding="utf-8") as txt_file, \
     open(json_output, "w", encoding="utf-8") as json_file:

    for page_number in tqdm(range(len(doc)), desc="Extracting pages"):

        page = doc[page_number]

        # Extract text
        page_text = page.get_text("text").strip()

        if not page_text:
            empty_pages += 1

        total_characters += len(page_text)

        # Save readable text with page number
        txt_file.write(
            f"\n\n========== PAGE {page_number + 1} ==========\n\n"
        )
        txt_file.write(page_text)

        # Save structured page data for future RAG
        page_data = {
            "page_number": page_number + 1,
            "text": page_text
        }

        json_file.write(json.dumps(page_data, ensure_ascii=False) + "\n")



print("\nPDF extraction completed!")
print("-----------------------------")
print("Total pages:", len(doc))
print("Total characters:", total_characters)
print("Empty pages:", empty_pages)
print("Text file:", text_output)
print("JSONL file:", json_output)
doc.close()