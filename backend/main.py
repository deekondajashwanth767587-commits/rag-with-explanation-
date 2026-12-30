import os
import logging
import requests

from collections import deque
from threading import Lock
from time import monotonic

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from scripts import rag_chat


# ==================================================
# 1. APPLICATION CONFIGURATION
# ==================================================

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger("llm_backend")

# Enable public mode before exposing the backend.
PUBLIC_MODE = os.getenv("LLM_PUBLIC_MODE", "0").strip() == "1"

app = FastAPI(
    title="LLM Textbook Assistant API",
    description="Textbook question answering using RAG and Qwen 2.5 3B.",
    version="1.0.0",

    # Disable interactive API documentation in public mode.
    docs_url=None if PUBLIC_MODE else "/docs",
    redoc_url=None if PUBLIC_MODE else "/redoc",
    openapi_url=None if PUBLIC_MODE else "/openapi.json"
)


# ==================================================
# 2. REQUEST PROTECTION
# ==================================================

# Allow at most 6 questions in a 60-second window.
ASK_LIMIT = 6
ASK_WINDOW_SECONDS = 60

ask_timestamps = deque()

rate_limit_lock = Lock()

# Only one question can use the AI model at a time.
generation_lock = Lock()


def enforce_request_limit():

    now = monotonic()

    with rate_limit_lock:

        # Remove timestamps older than 60 seconds.
        while (
            ask_timestamps
            and now - ask_timestamps[0] >= ASK_WINDOW_SECONDS
        ):

            ask_timestamps.popleft()

        # Reject requests after the limit is reached.
        if len(ask_timestamps) >= ASK_LIMIT:

            raise HTTPException(
                status_code=429,
                detail="Too many questions. Please try again later."
            )

        ask_timestamps.append(now)


# ==================================================
# 3. FRONTEND CONNECTION
# ==================================================

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://deekondajashwanth767587-commits.github.io",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# ==================================================
# 4. QUESTION REQUEST FORMAT
# ==================================================

class AskRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=2000
    )


# ==================================================
# 5. HOME ENDPOINT
# ==================================================

@app.get("/")
def home():

    return {
        "application": "LLM Textbook Assistant",
        "status": "online",
        "message": "Backend is running successfully."
    }


# ==================================================
# 6. BACKEND HEALTH CHECK
# ==================================================

@app.get("/health")
def health_check():

    ollama_tags_url = (
        rag_chat.OLLAMA_URL.rsplit("/", 1)[0]
        + "/tags"
    )

    try:

        response = requests.get(
            ollama_tags_url,
            timeout=5
        )

        response.raise_for_status()

        installed_models = response.json().get(
            "models", []
        )

        model_available = any(
            model.get("name") == rag_chat.LLM_MODEL
            or model.get("model") == rag_chat.LLM_MODEL
            for model in installed_models
        )

        if not model_available:

            return {
                "status": "degraded",
                "backend": "online",
                "ollama": "online",
                "model": rag_chat.LLM_MODEL,
                "message": "The required Qwen model was not found."
            }

        return {
            "status": "online",
            "backend": "online",
            "ollama": "online",
            "model": rag_chat.LLM_MODEL,
            "message": "The AI assistant is ready."
        }

    except requests.RequestException as error:

        logger.warning(
            "Ollama health check failed: %s",
            error
        )

        return {
            "status": "degraded",
            "backend": "online",
            "ollama": "offline",
            "model": rag_chat.LLM_MODEL,
            "message": "The Ollama service is unavailable."
        }


# ==================================================
# 7. QUESTION ANSWERING ENDPOINT
# ==================================================

@app.post("/ask")
def ask_question(request: AskRequest):

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=400,
            detail="Please enter a valid question."
        )

    # Only one generation can run at a time.
    if not generation_lock.acquire(blocking=False):

        raise HTTPException(
            status_code=429,
            detail="The AI is currently answering another question. Please try again shortly."
        )

    try:

        # Apply the request limit.
        enforce_request_limit()

        logger.info(
            "Received question. Length: %d characters",
            len(question)
        )

        # STEP 1: Retrieve relevant textbook passages.

        retrieved_chunks = rag_chat.retrieve_chunks(
            question
        )

        if not retrieved_chunks:

            return {
                "question": question,
                "answer": (
                    "The available textbook passages "
                    "are insufficient to answer this "
                    "question completely."
                ),
                "sources": []
            }

        # STEP 2: Build textbook context.

        context = rag_chat.build_context(
            retrieved_chunks
        )

        # STEP 3: Generate answer using Qwen.

        answer = rag_chat.generate_answer(
            question,
            context
        )

        # STEP 4: Return answer and source references.

        sources = [
            {
                "chunk_id": chunk["chunk_id"],
                "page_number": chunk["page_number"],
                "score": chunk["score"]
            }
            for chunk in retrieved_chunks
        ]

        return {
            "question": question,
            "answer": answer,
            "sources": sources
        }

    except HTTPException:

        # Preserve intentional HTTP error responses.
        raise

    except requests.RequestException as error:

        logger.exception("Ollama request failed")

        raise HTTPException(
            status_code=503,
            detail="The Qwen AI service is unavailable."
        ) from error

    except Exception as error:

        logger.exception("Question processing failed")

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while answering your question."
        ) from error

    finally:

        # Always release the generation lock.
        generation_lock.release()