
import json
import numpy as np
import torch
import faiss

from pathlib import Path
from transformers import AutoTokenizer, AutoModel


# --------------------------------------------------
# 1. PROJECT PATHS AND CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

INDEX_FILE = ROOT / "vector_db" / "book_faiss.index"

METADATA_FILE = (
    ROOT / "embeddings" / "embedding_metadata.jsonl"
)

MODEL_NAME = "BAAI/bge-small-en-v1.5"

TOP_K = 5
MAX_TOKENS = 512


# --------------------------------------------------
# 2. SELECT DEVICE
# --------------------------------------------------

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("Using device:", device)

if device.type == "cuda":
    print("GPU:", torch.cuda.get_device_name(0))


# --------------------------------------------------
# 3. LOAD TOKENIZER AND EMBEDDING MODEL
# --------------------------------------------------

print("\nLoading embedding model...")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

model = AutoModel.from_pretrained(MODEL_NAME).to(device)

model.eval()

print("Embedding model loaded!")


# --------------------------------------------------
# 4. LOAD FAISS INDEX
# --------------------------------------------------

print("\nLoading FAISS index...")

index = faiss.read_index(str(INDEX_FILE))

print("FAISS index loaded!")
print("Total vectors:", index.ntotal)


# --------------------------------------------------
# 5. LOAD CHUNK METADATA
# --------------------------------------------------

print("\nLoading chunk metadata...")

metadata = []

with open(METADATA_FILE, "r", encoding="utf-8") as file:

    for line in file:

        if line.strip():

            metadata.append(json.loads(line))


if len(metadata) != index.ntotal:

    raise ValueError(
        "Metadata count and FAISS vector count do not match!"
    )

print("Metadata loaded:", len(metadata))


# --------------------------------------------------
# 6. MEAN POOLING FUNCTION
# --------------------------------------------------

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


# --------------------------------------------------
# 7. CONVERT USER QUESTION INTO AN EMBEDDING
# --------------------------------------------------

def generate_query_embedding(question):

    query = (
        "Represent this sentence for searching relevant passages: "
        + question
    )

    encoded = tokenizer(
        query,
        padding=True,
        truncation=True,
        max_length=MAX_TOKENS,
        return_tensors="pt"
    )

    encoded = {
        key: value.to(device)
        for key, value in encoded.items()
    }

    with torch.inference_mode():

        model_output = model(**encoded)

        embedding = mean_pooling(
            model_output,
            encoded["attention_mask"]
        )

        embedding = torch.nn.functional.normalize(
            embedding,
            p=2,
            dim=1
        )

    return np.ascontiguousarray(
        embedding.cpu().numpy().astype(np.float32)
    )


# --------------------------------------------------
# 8. SEARCH THE TEXTBOOK
# --------------------------------------------------

def search_textbook(question):

    query_embedding = generate_query_embedding(question)

    scores, indices = index.search(
        query_embedding,
        TOP_K
    )

    print("\n========== SEARCH RESULTS ==========")

    for rank, (score, idx) in enumerate(
        zip(scores[0], indices[0]),
        start=1
    ):

        if idx == -1:
            continue

        chunk = metadata[idx]

        print(f"\nResult {rank}")
        print("-" * 50)

        print("Similarity score:", round(float(score), 4))

        print("Chunk ID:", chunk["chunk_id"])

        print("Page number:", chunk["page_number"])

        print("\nText:")
        print(chunk["text"])

        print("-" * 50)


# --------------------------------------------------
# 9. USER INPUT LOOP
# --------------------------------------------------

print("\n========== TEXTBOOK SEMANTIC SEARCH ==========")

while True:

    question = input(
        "\nEnter your question (or type 'exit'): "
    ).strip()

    if question.lower() == "exit":
        print("Search stopped.")
        break

    if not question:
        print("Please enter a question.")
        continue

    search_textbook(question)
