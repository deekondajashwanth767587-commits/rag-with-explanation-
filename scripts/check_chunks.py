
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHUNK_FILE = ROOT / "chunks" / "book_chunks.jsonl"

total_chunks = 0
empty_chunks = 0
duplicate_ids = 0
total_characters = 0

minimum_length = float("inf")
maximum_length = 0

seen_ids = set()
seen_pages = set()

with open(CHUNK_FILE, "r", encoding="utf-8") as file:

    for line_number, line in enumerate(file, start=1):

        if not line.strip():
            continue

        record = json.loads(line)

        chunk_id = record["chunk_id"]
        page_number = record["page_number"]
        text = record["text"]

        total_chunks += 1

        if not text.strip():
            empty_chunks += 1

        if chunk_id in seen_ids:
            duplicate_ids += 1

        seen_ids.add(chunk_id)
        seen_pages.add(page_number)

        length = len(text)

        total_characters += length
        minimum_length = min(minimum_length, length)
        maximum_length = max(maximum_length, length)

        if length > 1800:
            print(
                f"Warning: Chunk exceeds 1800 characters "
                f"at line {line_number}: {length}"
            )

print("\n========== CHUNK VALIDATION ==========")

print("Total chunks:", total_chunks)
print("Unique pages:", len(seen_pages))
print("Empty chunks:", empty_chunks)
print("Duplicate IDs:", duplicate_ids)
print("Total characters:", total_characters)

if total_chunks:
    print("Minimum chunk size:", minimum_length)
    print("Maximum chunk size:", maximum_length)
    print(
        "Average chunk size:",
        round(total_characters / total_chunks, 2)
    )

print("\nValidation completed!")
