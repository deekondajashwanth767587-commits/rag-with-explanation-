
import json
import numpy as np
import torch

from pathlib import Path
from transformers import AutoTokenizer, AutoModel

# ==========================================
# 1. PROJECT PATHS
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

# CHUNK_FILE = ROOT / "chunks" / "book_chunks.jsonl"
CHUNK_FILE = ROOT / "chunks" / "book_chunks_repaired.jsonl"

OUTPUT_DIR = ROOT / "embeddings"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

EMBEDDING_FILE = OUTPUT_DIR / "book_embeddings.npy"
METADATA_FILE = OUTPUT_DIR / "embedding_metadata.jsonl"

# ==========================================
# 2. EMBEDDING MODEL
# ==========================================

MODEL_NAME = "BAAI/bge-small-en-v1.5"

MAX_TOKENS = 512
BATCH_SIZE = 16

# ==========================================
# 3. SELECT DEVICE
# ==========================================

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("Using device:", device)

if device.type == "cuda":
    print("GPU:", torch.cuda.get_device_name(0))

# ==========================================
# 4. LOAD TOKENIZER
# ==========================================

print("\nLoading embedding tokenizer...")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

print("Tokenizer loaded successfully!")

# ==========================================
# 5. LOAD MODEL
# ==========================================

print("\nLoading embedding model...")

model = AutoModel.from_pretrained(MODEL_NAME)

model = model.to(device)
model.eval()

print("Model loaded successfully!")
print("Maximum sequence length:", MAX_TOKENS)

# ==========================================
# 6. LOAD TEXTBOOK CHUNKS
# ==========================================

print("\nLoading textbook chunks...")

chunks = []

with open(CHUNK_FILE, "r", encoding="utf-8") as file:

    for line in file:

        if line.strip():
            chunks.append(json.loads(line))

if not chunks:
    raise ValueError("No textbook chunks found!")

print("Total chunks loaded:", len(chunks))

texts = [chunk["text"] for chunk in chunks]

# ==========================================
# 7. MEAN POOLING
# ==========================================

def mean_pooling(model_output, attention_mask):

    token_embeddings = model_output.last_hidden_state

    mask = attention_mask.unsqueeze(-1).expand(
        token_embeddings.size()
    ).float()

    summed_embeddings = torch.sum(
        token_embeddings * mask,
        dim=1
    )

    summed_mask = torch.clamp(
        mask.sum(dim=1),
        min=1e-9
    )

    return summed_embeddings / summed_mask

# ==========================================
# 8. GENERATE EMBEDDINGS
# ==========================================

print("\nGenerating embeddings...")

all_embeddings = []

with torch.inference_mode():

    for start in range(0, len(texts), BATCH_SIZE):

        batch_texts = texts[start:start + BATCH_SIZE]

        encoded = tokenizer(
            batch_texts,
            padding=True,
            truncation=True,
            max_length=MAX_TOKENS,
            return_tensors="pt"
        )

        encoded = {
            key: value.to(device)
            for key, value in encoded.items()
        }

        model_output = model(**encoded)

        embeddings = mean_pooling(
            model_output,
            encoded["attention_mask"]
        )

        # L2 normalization
        embeddings = torch.nn.functional.normalize(
            embeddings,
            p=2,
            dim=1
        )

        all_embeddings.append(
            embeddings.cpu().numpy()
        )

        completed = min(
            start + BATCH_SIZE,
            len(texts)
        )

        print(
            f"Processed {completed}/{len(texts)} chunks",
            end="\r"
        )

# Combine all batches
embeddings = np.concatenate(
    all_embeddings,
    axis=0
)

# ==========================================
# 9. SAVE EMBEDDINGS
# ==========================================

np.save(EMBEDDING_FILE, embeddings)

# ==========================================
# 10. SAVE METADATA
# ==========================================

with open(METADATA_FILE, "w", encoding="utf-8") as file:

    for chunk in chunks:

        file.write(
            json.dumps(chunk, ensure_ascii=False) + "\n"
        )

# ==========================================
# 11. VALIDATION REPORT
# ==========================================

norms = np.linalg.norm(embeddings, axis=1)

print("\n\n========== EMBEDDING REPORT ==========")

print("Total chunks:", len(chunks))
print("Embedding shape:", embeddings.shape)
print("Embedding dimension:", embeddings.shape[1])
print("Embedding dtype:", embeddings.dtype)

print(
    "All embeddings finite:",
    np.isfinite(embeddings).all()
)

print(
    "All embeddings normalized:",
    np.allclose(norms, 1.0, atol=1e-4)
)

print("\nEmbeddings saved:", EMBEDDING_FILE)
print("Metadata saved:", METADATA_FILE)

print("\nEmbedding generation completed!")
