
import json
import numpy as np
from pathlib import Path

# Project paths
ROOT = Path(__file__).resolve().parent.parent

EMBEDDING_FILE = ROOT / "embeddings" / "book_embeddings.npy"
METADATA_FILE = ROOT / "embeddings" / "embedding_metadata.jsonl"

# Load embeddings
embeddings = np.load(EMBEDDING_FILE)

# Load metadata
chunks = []

with open(METADATA_FILE, "r", encoding="utf-8") as file:
    for line in file:
        if line.strip():
            chunks.append(json.loads(line))

print("Total embeddings:", len(embeddings))
print("Embedding dimensions:", embeddings.shape[1])

# Select a chunk
chunk_number = int(input("\nEnter chunk number (0 to 2829): "))

if chunk_number < 0 or chunk_number >= len(chunks):
    raise ValueError("Invalid chunk number!")

# Get selected chunk and its embedding
selected_chunk = chunks[chunk_number]
selected_embedding = embeddings[chunk_number]

# Display chunk information
print("\n========== CHUNK INFORMATION ==========")

print("Chunk ID:", selected_chunk["chunk_id"])
print("Page number:", selected_chunk["page_number"])
print("Chunk index:", selected_chunk["chunk_index"])

print("\nOriginal text:")
print(selected_chunk["text"])

# Display embedding
print("\n========== EMBEDDING VECTOR ==========")

print("Embedding shape:", selected_embedding.shape)
print("Total dimensions:", len(selected_embedding))

print("\nAll 384 embedding values:")
np.set_printoptions(
    precision=6,
    suppress=True,
    linewidth=120
)

print(selected_embedding)

print("\n========== VALIDATION ==========")

print("Vector norm:", np.linalg.norm(selected_embedding))
print("All values finite:", np.isfinite(selected_embedding).all())
