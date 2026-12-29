
import json
import re
from pathlib import Path

# Project paths
INPUT_FILE = Path("extracted_data_from_book/pages.jsonl")
OUTPUT_DIR = Path("cleaned_data")

OUTPUT_JSONL = OUTPUT_DIR / "cleaned_pages.jsonl"
OUTPUT_TEXT = OUTPUT_DIR / "cleaned_book.txt"
OUTPUT_REPORT = OUTPUT_DIR / "cleaning_report.json"


def clean_page_text(text):
    """Clean extracted text without destroying paragraph structure."""

    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Replace special whitespace characters
    text = text.replace("\u00a0", " ")
    text = text.replace("\u200b", "")

    # Remove unnecessary spaces and tabs
    lines = []
    for line in text.split("\n"):
        line = re.sub(r"[ \t]+", " ", line)
        lines.append(line.strip())

    text = "\n".join(lines)

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def main():

    print("Starting text cleaning...")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    total_pages = 0
    cleaned_pages = 0
    empty_pages = 0
    original_characters = 0
    cleaned_characters = 0

    with open(INPUT_FILE, "r", encoding="utf-8") as infile, \
         open(OUTPUT_JSONL, "w", encoding="utf-8") as json_out, \
         open(OUTPUT_TEXT, "w", encoding="utf-8") as text_out:

        for line in infile:

            if not line.strip():
                continue

            total_pages += 1

            page = json.loads(line)

            page_number = page["page_number"]
            original_text = page.get("text", "")

            original_characters += len(original_text)

            cleaned_text = clean_page_text(original_text)

            # Skip empty pages
            if not cleaned_text:
                empty_pages += 1
                continue

            cleaned_pages += 1
            cleaned_characters += len(cleaned_text)

            # Preserve original page number
            cleaned_page = {
                "page_number": page_number,
                "text": cleaned_text
            }

            json_out.write(
                json.dumps(cleaned_page, ensure_ascii=False) + "\n"
            )

            # Save readable text with page references
            text_out.write(
                f"\n========== PAGE {page_number} ==========\n\n"
            )
            text_out.write(cleaned_text + "\n")

            if total_pages % 100 == 0:
                print(f"Processed {total_pages} pages...")

    # Generate report
    report = {
        "total_pages": total_pages,
        "cleaned_pages": cleaned_pages,
        "empty_pages_removed": empty_pages,
        "original_characters": original_characters,
        "cleaned_characters": cleaned_characters,
        "output_jsonl": str(OUTPUT_JSONL),
        "output_text": str(OUTPUT_TEXT)
    }

    with open(OUTPUT_REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)

    print("\nText cleaning completed!")
    print("-----------------------------")
    print("Total pages:", total_pages)
    print("Cleaned pages:", cleaned_pages)
    print("Empty pages removed:", empty_pages)
    print("Original characters:", original_characters)
    print("Cleaned characters:", cleaned_characters)
    print("JSONL file:", OUTPUT_JSONL)
    print("Text file:", OUTPUT_TEXT)
    print("Report:", OUTPUT_REPORT)


if __name__ == "__main__":
    main()
