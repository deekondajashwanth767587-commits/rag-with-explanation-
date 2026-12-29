
import json
import re
from pathlib import Path

# ---------------------------------------
# 1. Project paths
# ---------------------------------------

ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = ROOT / "cleaned_data" / "cleaned_pages.jsonl"
OUTPUT_DIR = ROOT / "chunks"

OUTPUT_FILE = OUTPUT_DIR / "book_chunks.jsonl"
REPORT_FILE = OUTPUT_DIR / "chunking_report.json"

# ---------------------------------------
# 2. Chunking configuration
# ---------------------------------------

CHUNK_SIZE = 1800
CHUNK_OVERLAP = 200

# ---------------------------------------
# 3. Clean page formatting
# ---------------------------------------

def normalize_text(text):
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Normalize spaces without removing paragraph breaks
    lines = []

    for line in text.split("\n"):
        line = re.sub(r"[ \t]+", " ", line).strip()

        if line:
            lines.append(line)

    # Separate paragraphs
    return "\n\n".join(lines)


# ---------------------------------------
# 4. Split text into chunks
# ---------------------------------------

def split_into_chunks(text):

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:

        target_end = min(start + CHUNK_SIZE, text_length)

        if target_end == text_length:
            end = text_length

        else:
            # Prefer a paragraph or sentence boundary
            minimum_end = start + int(CHUNK_SIZE * 0.60)

            boundaries = [
                text.rfind("\n\n", minimum_end, target_end),
                text.rfind(". ", minimum_end, target_end),
                text.rfind("? ", minimum_end, target_end),
                text.rfind("! ", minimum_end, target_end),
            ]

            valid_boundaries = [b for b in boundaries if b >= minimum_end]

            if valid_boundaries:
                end = max(valid_boundaries)

                # Include the sentence-ending punctuation
                if text[end:end + 2] in [". ", "? ", "! "]:
                    end += 1
                else:
                    end += 2
            else:
                end = target_end

        chunk_text = text[start:end].strip()

        if chunk_text:
            chunks.append(chunk_text)

        if end >= text_length:
            break

        # Move forward while retaining overlap
        next_start = max(start + 1, end - CHUNK_OVERLAP)

        # Avoid beginning in the middle of a word
        while (
            next_start < end
            and next_start > 0
            and not text[next_start - 1].isspace()
            and not text[next_start].isspace()
        ):
            next_start += 1

        start = next_start

    return chunks


# ---------------------------------------
# 5. Main processing
# ---------------------------------------

def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    total_pages = 0
    total_chunks = 0
    total_characters = 0

    print("Starting textbook chunking...\n")

    with open(INPUT_FILE, "r", encoding="utf-8") as source, \
         open(OUTPUT_FILE, "w", encoding="utf-8") as output:

        for line in source:

            if not line.strip():
                continue

            page = json.loads(line)

            page_number = page["page_number"]
            text = normalize_text(page.get("text", ""))

            total_pages += 1

            if not text:
                continue

            page_chunks = split_into_chunks(text)

            for index, chunk in enumerate(page_chunks, start=1):

                record = {
                    "chunk_id": f"page_{page_number}_chunk_{index}",
                    "page_number": page_number,
                    "chunk_index": index,
                    "char_count": len(chunk),
                    "text": chunk
                }

                output.write(
                    json.dumps(record, ensure_ascii=False) + "\n"
                )

                total_chunks += 1
                total_characters += len(chunk)

            if total_pages % 100 == 0:
                print(f"Processed {total_pages} pages...")

    # ---------------------------------------
    # 6. Save report
    # ---------------------------------------

    report = {
        "total_pages_processed": total_pages,
        "total_chunks": total_chunks,
        "total_characters": total_characters,
        "chunk_size": CHUNK_SIZE,
        "chunk_overlap": CHUNK_OVERLAP,
        "average_chunk_characters": (
            round(total_characters / total_chunks, 2)
            if total_chunks else 0
        )
    }

    with open(REPORT_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nChunking completed!")
    print("Pages processed:", total_pages)
    print("Total chunks:", total_chunks)
    print("Total characters:", total_characters)
    print("Average chunk size:", report["average_chunk_characters"])
    print("Output:", OUTPUT_FILE)
    print("Report:", REPORT_FILE)


if __name__ == "__main__":
    main()
