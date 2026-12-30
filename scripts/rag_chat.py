
import json
import numpy as np
import torch
import faiss
import requests

from pathlib import Path
from transformers import AutoTokenizer, AutoModel


# ==================================================
# 1. CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parent.parent

INDEX_FILE = ROOT / "vector_db" / "book_faiss.index"

METADATA_FILE = (
    ROOT / "embeddings" / "embedding_metadata.jsonl"
)

EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"

LLM_MODEL = "qwen2.5:3b"

OLLAMA_URL = "http://localhost:11434/api/chat"

TOP_K = 5

MAX_TOKENS = 512


# ==================================================
# 2. SELECT DEVICE
# ==================================================

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("\nUsing device:", device)

if device.type == "cuda":

    print("GPU:", torch.cuda.get_device_name(0))


# ==================================================
# 3. LOAD BGE MODEL
# ==================================================

print("\nLoading BGE embedding model...")

tokenizer = AutoTokenizer.from_pretrained(
    EMBEDDING_MODEL
)

embedding_model = AutoModel.from_pretrained(
    EMBEDDING_MODEL
).to(device)

embedding_model.eval()

print("BGE model loaded successfully!")


# ==================================================
# 4. LOAD FAISS INDEX
# ==================================================

print("\nLoading FAISS index...")

if not INDEX_FILE.exists():

    raise FileNotFoundError(
        f"FAISS index not found: {INDEX_FILE}"
    )

index = faiss.read_index(str(INDEX_FILE))

print("FAISS index loaded!")
print("Total vectors:", index.ntotal)


# ==================================================
# 5. LOAD METADATA
# ==================================================

print("\nLoading chunk metadata...")

metadata = []

with open(
    METADATA_FILE,
    "r",
    encoding="utf-8"
) as file:

    for line in file:

        if line.strip():

            metadata.append(json.loads(line))


if len(metadata) != index.ntotal:

    raise ValueError(
        "Metadata count does not match FAISS vectors!"
    )

print("Metadata loaded:", len(metadata))


# ==================================================
# 6. MEAN POOLING
# ==================================================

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


# ==================================================
# 7. GENERATE QUESTION EMBEDDING
# ==================================================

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

        model_output = embedding_model(**encoded)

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


# ==================================================
# 8. RETRIEVE RELEVANT CHUNKS
# ==================================================

def retrieve_chunks(question):

    query_embedding = generate_query_embedding(
        question
    )

    scores, indices = index.search(
        query_embedding,
        TOP_K
    )

    retrieved_chunks = []

    for score, idx in zip(scores[0], indices[0]):

        if idx == -1:
            continue

        chunk = metadata[idx]

        retrieved_chunks.append({
            "score": float(score),
            "chunk_id": chunk["chunk_id"],
            "page_number": chunk["page_number"],
            "text": chunk["text"]
        })

    return retrieved_chunks


# ==================================================
# 9. BUILD CONTEXT FOR THE LLM
# ==================================================

def build_context(retrieved_chunks):

    context_parts = []

    for number, chunk in enumerate(
        retrieved_chunks,
        start=1
    ):

        passage = f"""
PASSAGE {number}

PDF PAGE: {chunk['page_number']}

CHUNK ID: {chunk['chunk_id']}

TEXT:
{chunk['text']}
"""

        context_parts.append(passage)

    return "\n\n".join(context_parts)


# ==================================================
# 10. GENERATE ANSWER USING OLLAMA
# ==================================================


def generate_answer(question, context):

    system_prompt = """
You are an educational textbook assistant.

Your responsibility is to explain textbook concepts
using the supplied textbook passages.

STRICT RULES:

1. Use only information supported by the supplied context.

2. Do not introduce additional facts from your own knowledge.

3. If the context does not contain enough information,
   clearly say that the available textbook passages
   are insufficient to answer the question completely.

4. Explain concepts in simple language suitable for students.

5. Organize answers using headings and bullet points.

6. Include PDF page citations for factual statements.

7. Use only page numbers explicitly provided in the context.

8. Do not invent textbook references or page numbers.

9. Avoid unnecessary repetition.

10. Finish every sentence and section properly.

11. This application is for educational purposes,
    not medical diagnosis or treatment.
"""

    user_prompt = f"""
TEXTBOOK CONTEXT:

{context}

STUDENT QUESTION:

{question}

INSTRUCTIONS:

Answer the question using the textbook context.

Include relevant PDF page citations.

Keep the explanation clear, accurate and complete.
Do not add unrelated information.
"""

    print("\nGenerating answer using Qwen...")

    response = requests.post(
        OLLAMA_URL,

        json={
            "model": LLM_MODEL,

            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],

            "stream": False,

            "options": {
                "temperature": 0.1,
                "num_predict": 1000,
                "num_ctx": 4096
            }
        },

        timeout=300
    )

    response.raise_for_status()

    result = response.json()
    print("Ollama finish reason:", result.get("done_reason"))
    print("Generated tokens:", result.get("eval_count"))

    answer = result["message"]["content"]

    return answer

# ==================================================
# 11. COMPLETE RAG PIPELINE
# ==================================================

def rag_pipeline(question):

    print("\nRetrieving textbook passages...")

    retrieved_chunks = retrieve_chunks(question)

    if not retrieved_chunks:

        print("No relevant textbook passages found.")

        return

    print(
        "\nRetrieved passages:",
        len(retrieved_chunks)
    )

    context = build_context(retrieved_chunks)

    answer = generate_answer(
        question,
        context
    )

    print("\n")
    print("=" * 60)

    print("GENERATED ANSWER")

    print("=" * 60)

    print(answer)

    print("\n")
    print("=" * 60)

    print("RETRIEVED SOURCES")

    print("=" * 60)

    for chunk in retrieved_chunks:

        print(
            f"PDF Page: {chunk['page_number']} | "
            f"Score: {chunk['score']:.4f} | "
            f"Chunk: {chunk['chunk_id']}"
        )


# ==================================================
# 12. CHAT LOOP
# ==================================================

def main():

    print("\n" + "=" * 60)

    print("LOCAL TEXTBOOK RAG SYSTEM")

    print("=" * 60)

    print("Embedding model:", EMBEDDING_MODEL)

    print("Language model:", LLM_MODEL)

    print("\nType 'exit' to stop.")

    while True:

        question = input(
            "\nAsk your textbook question: "
        ).strip()

        if question.lower() == "exit":

            print("\nRAG system stopped.")

            break

        if not question:

            print("Please enter a question.")

            continue

        try:

            rag_pipeline(question)

        except requests.exceptions.ConnectionError:

            print(
                "\nERROR: Cannot connect to Ollama."
            )

            print(
                "Make sure Ollama is running."
            )

        except requests.exceptions.Timeout:

            print(
                "\nERROR: Ollama request timed out."
            )

        except requests.exceptions.RequestException as error:

            print("\nOllama API error:", error)


if __name__ == "__main__":

    main()
