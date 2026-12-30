SLLM — Small Language Model Textbook Assistant
A textbook-focused learning assistant built with Retrieval-Augmented Generation (RAG). The application retrieves relevant textbook passages with BGE embeddings and FAISS, then uses a locally hosted Qwen 2.5 3B model through Ollama to generate an answer grounded in the retrieved context.
Live website: Open the RAG Textbook Assistant

Backend: The website is hosted on GitHub Pages, but the AI backend currently runs on the project owner's Windows laptop and is exposed for the demo through Tailscale Funnel. The laptop, FastAPI server, Ollama, and Tailscale Funnel must be running for live question answering to work.

1. Project at a glance
The project separates the user interface from the AI processing system:
- Frontend: React + TypeScript + Vite. GitHub Pages hosts the built static website.
- Public connection: Tailscale Funnel provides an HTTPS entry point and forwards requests to the FastAPI service on the laptop.
- Backend API: FastAPI validates requests, checks the health of the local AI service, retrieves relevant passages, and returns the generated answer with source information.
- Embedding model: BAAI/bge-small-en-v1.5 converts a user's question into a vector representation.
- Vector retrieval: FAISS searches the pre-built textbook vector index for similar passages. Metadata associates retrieved chunks with their identifiers and page numbers.
- Language model: Ollama serves qwen2.5:3b locally. The model receives the retrieved context and the user's question and generates the response.
Main technologies
Layer	Technology	Responsibility
Frontend	React, TypeScript, Vite	User interface and API requests
Frontend hosting	GitHub Pages	Hosts the compiled website
Public tunnel	Tailscale Funnel	HTTPS access to the laptop-hosted API
Backend	Python, FastAPI, Uvicorn	API endpoints and RAG orchestration
Text embeddings	BAAI/bge-small-en-v1.5	Converts questions and document chunks into vectors
Vector search	FAISS	Finds relevant pre-indexed textbook chunks
Metadata	JSONL metadata file	Maps retrieved vectors/chunks to source identifiers and pages
LLM runtime	Ollama	Runs the local language model
LLM	qwen2.5:3b	Generates an answer using the retrieved context
2. System architecture — big picture
The following diagram shows how the browser, GitHub Pages, Tailscale Funnel, FastAPI, BGE, FAISS, and Qwen work together.
```mermaid
flowchart TD
    U[User] -->|Enters a question| B[Browser]
    B <-->|Loads website assets| GH[GitHub Pages<br/>React + TypeScript frontend]
    B -->|HTTPS request: POST /ask| TF[Tailscale Funnel<br/>Public HTTPS endpoint]
    TF -->|Forwards request to localhost| API[FastAPI backend<br/>127.0.0.1:8000]

    subgraph LAPTOP[Windows laptop — local AI environment]
        API --> V[Validate request and apply limits]
        V --> EMB[BGE embedding model<br/>bge-small-en-v1.5]
        EMB -->|Question vector| SEARCH[FAISS similarity search]
        INDEX[(Pre-built FAISS textbook index)] --> SEARCH
        META[(Chunk metadata JSONL)] -->|Chunk text, IDs, page information| SEARCH
        SEARCH --> RET[Select relevant textbook passages]
        RET --> CTX[Build prompt with retrieved context]
        CTX -->|Prompt + question| O[Ollama local API]
        O --> Q[Qwen 2.5 3B]
        Q -->|Generated answer| API
    end

    API -->|Answer + source information| TF
    TF -->|HTTPS response| B
    B -->|Displays answer and sources| U
```
Important: The textbook's document chunks are embedded and indexed during the data-preparation/indexing stage. When a user asks a question, the system embeds the question, searches the existing FAISS index, and retrieves the corresponding passages. It does not rebuild the entire textbook index for every question.
3. What happens when a user asks a question?
This is the runtime query lifecycle, from the moment the user presses Send until the answer appears in the browser.
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as React frontend
    participant Pages as GitHub Pages
    participant Funnel as Tailscale Funnel
    participant API as FastAPI backend
    participant BGE as BGE embedding model
    participant FAISS as FAISS index + metadata
    participant Ollama as Ollama
    participant Qwen as Qwen 2.5 3B

    User->>UI: Enter question and submit
    UI->>Pages: Website already loaded from Pages
    UI->>Funnel: HTTPS POST /ask with question
    Funnel->>API: Forward to 127.0.0.1:8000
    API->>API: Validate question and check request limits
    API->>BGE: Encode the question
    BGE-->>API: Return question embedding vector
    API->>FAISS: Search for nearest vectors
    FAISS-->>API: Return matching chunk IDs and scores
    API->>FAISS: Resolve chunk metadata and source pages
    FAISS-->>API: Return relevant passage text and page information
    API->>API: Build context-grounded prompt
    API->>Ollama: Send prompt to local Ollama API
    Ollama->>Qwen: Run generation with Qwen 2.5 3B
    Qwen-->>Ollama: Generated answer
    Ollama-->>API: Return generated response
    API-->>Funnel: JSON answer and source details
    Funnel-->>UI: HTTPS response
    UI-->>User: Display answer and references
```
Runtime steps in plain language
1. Question entry: The user types a question in the React website and submits it.
2. Frontend request: The frontend calls the configured backend URL and sends the question to POST /ask as JSON.
3. Tunnel forwarding: Tailscale Funnel receives the HTTPS request and forwards it to the FastAPI service listening on the laptop at 127.0.0.1:8000.
4. Request validation: FastAPI validates the question and applies the backend's request controls.
5. Question embedding: BGE converts the question into a numeric vector. The vector captures semantic information about the question.
6. FAISS retrieval: FAISS compares the question vector with the vectors already stored in the textbook index and returns the nearest matching entries.
7. Passage lookup: The backend uses the matching chunk identifiers and metadata to obtain the associated text and source-page information.
8. Context construction: The backend combines the retrieved passages and the user's question into the prompt for the language model.
9. LLM generation: FastAPI sends the prompt to the local Ollama API. Ollama runs Qwen 2.5 3B and generates a response using the supplied context.
10. Response delivery: FastAPI returns the answer and source information as JSON. The response travels back through Tailscale Funnel to the browser, where the frontend displays it.
4. UML-style component diagram
This component view highlights the responsibilities and connections between the main software modules.
```mermaid
flowchart LR
    subgraph CLIENT[Client layer]
        USER[User]
        REACT[React UI]
        CLIENTAPI[Frontend API module]
        USER --> REACT --> CLIENTAPI
    end

    subgraph NETWORK[Public connection layer]
        PAGES[GitHub Pages]
        FUNNEL[Tailscale Funnel]
        PAGES -. Hosts compiled UI .-> REACT
        CLIENTAPI -->|HTTPS| FUNNEL
    end

    subgraph SERVER[Backend layer — laptop]
        ROUTES[FastAPI routes<br/>/health and /ask]
        LIMITS[Validation, rate limit<br/>and generation lock]
        RAG[RAG orchestration module]
        ROUTES --> LIMITS --> RAG
    end

    subgraph RETRIEVAL[Retrieval components]
        ENCODER[BGE encoder]
        STORE[(FAISS vector index)]
        DATA[(Chunk metadata)]
        CONTEXT[Context builder]
        RAG --> ENCODER --> STORE
        STORE --> CONTEXT
        DATA --> CONTEXT
    end

    subgraph GENERATION[Generation components]
        OLLAMA[Ollama API]
        MODEL[Qwen 2.5 3B]
        CONTEXT --> OLLAMA --> MODEL
    end

    FUNNEL --> ROUTES
    MODEL -->|Generated text| RAG
    RAG -->|Answer and sources| ROUTES
    ROUTES -->|JSON response| FUNNEL
```
Component responsibilities
Component	What it does
React UI	Collects the question and renders the answer, status, and source details.
Frontend API module	Calls the backend health and question endpoints.
GitHub Pages	Delivers the static frontend build to the browser. It does not run the LLM.
Tailscale Funnel	Exposes the laptop API through a public HTTPS endpoint and forwards traffic to the local service.
FastAPI	Provides HTTP endpoints and coordinates request processing.
BGE encoder	Converts the incoming question into an embedding vector.
FAISS	Searches the precomputed vector index for relevant chunks.
Metadata file	Stores the information needed to map retrieved entries to chunk text and page references.
Context builder	Prepares the retrieved passages and question for the LLM.
Ollama	Hosts the local model API and runs inference.
Qwen 2.5 3B	Generates the natural-language answer from the supplied prompt and context.
5. Document indexing and retrieval preparation
RAG has two distinct phases: index preparation and question answering. The preparation phase happens before users ask questions. It creates the searchable representation of the textbook.
```mermaid
flowchart TD
    DOC[Source textbook document] --> EXTRACT[Extract document text]
    EXTRACT --> CHUNK[Split text into smaller chunks]
    CHUNK --> EMBED[Generate an embedding for each chunk<br/>with BGE]
    EMBED --> VECTORS[Document embedding vectors]
    VECTORS --> BUILD[Build FAISS index]
    BUILD --> INDEX[(book_faiss.index)]
    CHUNK --> META[Store chunk text and source metadata]
    META --> JSONL[(embedding_metadata.jsonl)]
    INDEX --> READY[Retrieval data ready for backend]
    JSONL --> READY
```
Why indexing is done beforehand
A textbook may contain many pages and thousands of chunks. Embedding every document chunk each time a user asks a question would be unnecessarily expensive and slow. Instead, the application prepares the document embeddings and FAISS index in advance. At runtime, only the new question needs to be embedded before the search.

The current local project uses a FAISS index containing 2,835 vectors. The index and textbook-derived metadata/data are local project assets and are not included in the public source repository.
Query-time retrieval, step by step
- The question is encoded using the same embedding model family used to encode the document chunks.
- FAISS searches the stored document vectors for the closest matches to the question vector.
- The retrieved entries are connected to their chunk text and source information using the metadata.
- The selected passages are assembled into context for Qwen.
The similarity score is a retrieval measure; it is not itself a guarantee that a passage is correct or that the generated answer is medically authoritative.
6. API flow
The frontend communicates with the backend through two main endpoints.
Method	Endpoint	Purpose
GET	/health	Checks whether the backend and its local AI dependencies are available.
POST	/ask	Accepts a question, performs retrieval and generation, and returns the answer with source information.
GET /health
The frontend uses this endpoint to determine whether the laptop-hosted backend is reachable and report its service status. The response includes health information such as backend status, Ollama status, model information, and a message.

Example request:
GET /health
POST /ask
The frontend sends a JSON body containing the question.

Example request:
POST /ask
Content-Type: application/json

{
  "question": "What is the function of the mitochondria?"
}
The response contains the original question, generated answer, and source entries. Each source entry identifies a retrieved chunk and includes page and retrieval-score information.

Example response shape (illustrative):
{
  "question": "What is the function of the mitochondria?",
  "answer": "The mitochondrion is involved in producing cellular energy...",
  "sources": [
    {
      "chunk_id": "example-chunk-id",
      "page_number": 42,
      "score": 0.82
    }
  ]
}
The sample answer, chunk ID, page number, and score above are illustrative; actual values depend on the user's question and the retrieved index entries.
API request sequence
```mermaid
sequenceDiagram
    autonumber
    participant Browser
    participant Frontend as frontend/src/lib/api.ts
    participant Tunnel as Tailscale Funnel
    participant Backend as FastAPI

    Browser->>Frontend: checkBackend()
    Frontend->>Tunnel: GET /health
    Tunnel->>Backend: Forward health request
    Backend-->>Tunnel: Health JSON
    Tunnel-->>Frontend: HTTP response
    Frontend-->>Browser: Backend health state

    Browser->>Frontend: askQuestion(question)
    Frontend->>Tunnel: POST /ask + JSON question
    Tunnel->>Backend: Forward ask request
    Backend->>Backend: Retrieval + context + LLM generation
    Backend-->>Tunnel: Answer + sources JSON
    Tunnel-->>Frontend: HTTP response
    Frontend-->>Browser: Render answer and sources
```
7. Deployment architecture
The frontend and backend are deployed separately. GitHub Pages hosts the website files, while the AI computation stays on the Windows laptop.
```mermaid
flowchart TB
    DEV[Developer pushes code to GitHub main branch]
    REPO[GitHub repository]
    ACTIONS[GitHub Actions workflow]
    BUILD[Install frontend dependencies<br/>and run production build]
    ARTIFACT[Upload frontend dist artifact]
    PAGES[GitHub Pages hosting]
    VISITOR[Visitor browser]

    DEV --> REPO --> ACTIONS --> BUILD --> ARTIFACT --> PAGES
    VISITOR <-->|Loads static website| PAGES

    subgraph LAPTOP[Owner's Windows laptop — must be online]
        UV[Uvicorn + FastAPI<br/>127.0.0.1:8000]
        TS[Tailscale Funnel]
        OL[Ollama + Qwen 2.5 3B]
        RAGDATA[BGE + FAISS + chunk metadata]
        TS --> UV
        UV --> RAGDATA
        UV --> OL
    end

    VISITOR -->|HTTPS API calls| TS
```
Deployment responsibilities
GitHub Actions and GitHub Pages
1. A push to the main branch triggers the frontend deployment workflow when its configured path filters match.
2. GitHub Actions installs frontend dependencies with npm ci.
3. The workflow builds the Vite application and supplies the repository variable VITE_API_BASE_URL to the build.
4. The generated frontend/dist directory is uploaded as a Pages artifact.
5. The deploy job publishes that artifact to GitHub Pages.
Windows laptop and Tailscale Funnel
1. The laptop runs the FastAPI application through Uvicorn on 127.0.0.1:8000.
2. Tailscale Funnel exposes the configured HTTPS address and forwards incoming requests to the local FastAPI port.
3. Ollama must be running and the configured Qwen model must be available locally.
4. The BGE model, FAISS index, and metadata must be accessible to the backend.
Availability note: GitHub Pages may continue serving the frontend even when the laptop is offline. However, /health and /ask will not work until the laptop, backend, Ollama, and Funnel are available again.

8. Repository structure
rag-with-explanation-/
├── .github/
│   └── workflows/
│       └── deploy.yml          # GitHub Pages deployment workflow
├── backend/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application and endpoints
│   └── requirements.txt        # Python backend dependencies
├── frontend/
│   ├── public/                 # Static frontend assets
│   ├── src/
│   │   ├── lib/
│   │   │   └── api.ts          # Frontend API calls
│   │   ├── App.tsx             # Main React application
│   │   ├── App.css             # Application styles
│   │   ├── index.css           # Global styles
│   │   └── main.tsx            # React entry point
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.ts
├── scripts/
│   └── rag_chat.py             # Retrieval and generation logic
├── README.md
└── .gitignore
The local working environment also contains the FAISS index, embedding metadata, model caches, textbook-derived material, and the Python virtual environment. These files are intentionally excluded from the public repository.
9. Run the project locally
These instructions assume Windows PowerShell and that the required local assets and models have already been prepared.
Prerequisites
- Python and a project virtual environment
- Node.js and npm
- Ollama installed, with qwen2.5:3b available
- The BGE embedding model available to the Python environment
- The locally prepared FAISS index and matching metadata
- Tailscale only if you want to expose the local backend to the public website
Start Ollama
Make sure the Ollama service is running and the model is available:
ollama run qwen2.5:3b
Start the FastAPI backend
From the project root:
cd C:\Users\Jashwanth\iare\sllm
.\ml_venv\Scripts\Activate.ps1
$env:LLM_PUBLIC_MODE = "1"
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
The API should be available locally at:
- Health: http://127.0.0.1:8000/health
- Ask: http://127.0.0.1:8000/ask
The application can disable the automatically generated API documentation routes in public mode.
Start the frontend locally
Open another PowerShell terminal:
cd C:\Users\Jashwanth\iare\sllm\frontend
npm ci
$env:VITE_API_BASE_URL = "http://127.0.0.1:8000"
npm run dev
Open the local Vite URL printed in the terminal, normally http://localhost:5173.
Production frontend configuration
In the GitHub repository, open Settings → Secrets and variables → Actions → Variables and configure:
Variable	Value
VITE_API_BASE_URL	Your Tailscale Funnel HTTPS backend URL, without a trailing slash
The deployment workflow reads this variable during the production build. Do not put private credentials or secret keys in a VITE_ variable: frontend environment variables are included in the public browser bundle.
10. Security, limitations, and operational notes
- Public endpoint: Tailscale Funnel makes the configured backend reachable over the internet. Do not treat an unlisted URL as authentication.
- Rate limiting: The backend includes a basic request limit and a generation lock to reduce bursts and overlapping model generation. These controls are not a substitute for user authentication, abuse monitoring, or a production API gateway.
- CORS: CORS controls which browser origins may read responses. It is not an authentication mechanism and does not prevent non-browser clients from sending requests.
- Laptop availability: The AI backend depends on the laptop's power, internet connection, Python process, Tailscale Funnel, and Ollama service.
- Performance: Answer generation speed depends on the laptop hardware, available GPU memory, model settings, prompt size, and retrieved context.
- Grounding: RAG supplies relevant passages to the language model, but generated answers can still be incomplete or incorrect. Users should verify important information against the cited source material.
- Educational use: This project is a learning and demonstration system, not a medical diagnostic tool or a substitute for qualified professional advice.
11. Textbook source and licensing
The project has been developed using material from:
- Title: Anatomy and Physiology 2e
- Publisher: OpenStax
- Source: OpenStax — Anatomy and Physiology 2e
- License listed by the source: CC BY-NC-SA 4.0
Important licensing notice: Textbook redistribution and use in AI systems are subject to OpenStax licensing conditions. Written permission must be obtained for the project's intended LLM/RAG use before distributing or ingesting textbook-derived material. The textbook PDF and derived textbook data are not included in this public repository.
12. Current project status
The frontend is deployed on GitHub Pages. The RAG backend is designed to run locally on the project owner's Windows laptop and be reached through Tailscale Funnel. The project is under development, and its deployment is intended as a demonstration of an end-to-end local-LLM RAG application.
13. Author and project links
- Website: RAG Textbook Assistant
- Repository: rag-with-explanation- on GitHub