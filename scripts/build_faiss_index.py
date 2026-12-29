
import json
import numpy as np
import faiss

from pathlib import Path

# ==========================================
# 1. PROJECT PATHS
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

EMBEDDING_FILE = ROOT / "embeddings" / "book_embeddings.npy"

METADATA_FILE = ROOT / "embeddings" / "embedding_metadata.jsonl"

INDEX_DIR = ROOT / "vector_db"
INDEX_DIR.mkdir(parents=True, exist_ok=True)

FAISS_INDEX_FILE = INDEX_DIR / "book_faiss.index"

# ==========================================
# 2. LOAD EMBEDDINGS
# ==========================================

print("Loading embeddings...")

embeddings = np.load(EMBEDDING_FILE)

print("Embedding shape:", embeddings.shape)

# ==========================================
# 3. LOAD METADATA
# ==========================================

print("\nLoading metadata...")

metadata = []

with open(METADATA_FILE, "r", encoding="utf-8") as file:

    for line in file:

        if line.strip():
            metadata.append(json.loads(line))

print("Metadata records:", len(metadata))

# ==========================================
# 4. VALIDATE DATA
# ==========================================

if len(embeddings) != len(metadata):
    raise ValueError("Embedding and metadata counts do not match!")

if embeddings.ndim != 2:
    raise ValueError("Embeddings must be a 2D matrix!")

if not np.isfinite(embeddings).all():
    raise ValueError("Embeddings contain invalid values!")

if embeddings.shape[1] != 384:
    raise ValueError("Unexpected embedding dimension!")

# ==========================================
# 5. CREATE FAISS INDEX
# ==========================================

print("\nCreating FAISS index...")

dimension = embeddings.shape[1]

index = faiss.IndexFlatIP(dimension)

# ==========================================
# 6. ADD VECTORS
# ==========================================

index.add(
    np.ascontiguousarray(embeddings, dtype=np.float32)
)

print("Vectors added:", index.ntotal)

# ==========================================
# 7. SAVE FAISS INDEX
# ==========================================

faiss.write_index(index, str(FAISS_INDEX_FILE))

print("\nFAISS index saved successfully!")

# ==========================================
# 8. VALIDATION REPORT
# ==========================================

print("\n========== FAISS INDEX REPORT ==========")

print("Total vectors:", index.ntotal)

print("Vector dimensions:", index.d)

print("Metadata records:", len(metadata))

print("Index type:", type(index).__name__)

print("Index file:", FAISS_INDEX_FILE)

print("\nFAISS index creation completed!")
