
import json
from pathlib import Path
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = ROOT / "chunks" / "book_chunks.jsonl"
OUTPUT_FILE = ROOT / "chunks" / "book_chunks_repaired.jsonl"

MODEL_NAME = "BAAI/bge-small-en-v1.5"
MAX_TOKENS = 512

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

# Leave room for special tokens and avoid the exact limit.
SAFE_TOKEN_LIMIT = 500


def count_tokens(text):
    return len(
        tokenizer(
            text,
            add_special_tokens=True,
            truncation=False
        )["input_ids"]
    )


def split_long_text(text):
    """
    Split text into smaller pieces without dropping text.
    """

    words = text.split()

    result = []
    current_words = []

    for word in words:

        candidate = " ".join(current_words + [word])

        if count_tokens(candidate) <= SAFE_TOKEN_LIMIT:
            current_words.append(word)

        else:
            if current_words:
                result.append(" ".join(current_words))

            current_words = [word]

    if current_words:
        result.append(" ".join(current_words))

    return result


original_chunks = []

with open(INPUT_FILE, "r", encoding="utf-8") as file:
    for line in file:
        if line.strip():
            original_chunks.append(json.loads(line))


repaired_chunks = []

split_count = 0

for chunk in original_chunks:

    text = chunk["text"]

    if count_tokens(text) <= MAX_TOKENS:

        repaired_chunks.append(chunk)

    else:

        split_count += 1

        pieces = split_long_text(text)

        for i, piece in enumerate(pieces):

            new_chunk = chunk.copy()

            new_chunk["chunk_id"] = (
                f'{chunk["chunk_id"]}_part_{i + 1}'
            )

            new_chunk["chunk_index"] = len(repaired_chunks)

            new_chunk["text"] = piece

            new_chunk["char_count"] = len(piece)

            repaired_chunks.append(new_chunk)


# Validate the repaired chunks.
for chunk in repaired_chunks:

    tokens = count_tokens(chunk["text"])

    if tokens > MAX_TOKENS:
        raise ValueError(
            f'Chunk still exceeds token limit: {chunk["chunk_id"]}'
        )


with open(OUTPUT_FILE, "w", encoding="utf-8") as file:

    for chunk in repaired_chunks:

        file.write(
            json.dumps(chunk, ensure_ascii=False) + "\n"
        )


print("\n========== REPAIR REPORT ==========")

print("Original chunks:", len(original_chunks))
print("Oversized chunks split:", split_count)
print("Final chunks:", len(repaired_chunks))
print("Additional chunks:", len(repaired_chunks) - len(original_chunks))

print("Output file:", OUTPUT_FILE)

print("\nAll chunks are within the token limit!")
