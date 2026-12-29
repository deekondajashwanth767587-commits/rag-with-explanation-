
import json
from pathlib import Path
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent

CHUNK_FILE = ROOT / "chunks" / "book_chunks.jsonl"

MODEL_NAME = "BAAI/bge-small-en-v1.5"

print("Loading embedding model tokenizer...")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

MAX_TOKENS = tokenizer.model_max_length

# Safety fallback if tokenizer does not report a usable limit
if MAX_TOKENS > 100000:
    MAX_TOKENS = 512

print("Tokenizer loaded successfully!")
print("Maximum token length:", MAX_TOKENS)

token_lengths = []
exceeding_chunks = 0
total_chunks = 0

with open(CHUNK_FILE, "r", encoding="utf-8") as file:

    for line in file:

        if not line.strip():
            continue

        record = json.loads(line)

        text = record["text"]

        tokens = tokenizer(
            text,
            add_special_tokens=True,
            truncation=False
        )["input_ids"]

        length = len(tokens)

        token_lengths.append(length)
        total_chunks += 1

        if length > MAX_TOKENS:
            exceeding_chunks += 1

print("\n========== TOKEN LENGTH REPORT ==========")

print("Total chunks:", total_chunks)
print("Maximum model tokens:", MAX_TOKENS)
print("Shortest chunk:", min(token_lengths))
print("Longest chunk:", max(token_lengths))

average = sum(token_lengths) / len(token_lengths)

print("Average tokens per chunk:", round(average, 2))

print("Chunks exceeding token limit:", exceeding_chunks)

percentage = (exceeding_chunks / total_chunks) * 100

print("Percentage exceeding limit:", round(percentage, 2), "%")

print("\nToken inspection completed!")
