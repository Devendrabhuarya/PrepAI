# PrepPilot AI — Adaptive Interview Preparation Assistant

PrepPilot AI is a full-stack, resume-oriented AI learning application for technical interview preparation. Learners practise questions about Operating Systems, Computer Networks, DBMS, and Data Structures & Algorithms. The system retrieves relevant study passages, evaluates typed answers against a rubric, shows missing concepts with source references, stores learning history, and recommends the next difficulty or revision action.

> **Project status:** Runnable MVP scaffold. The application includes the frontend, FastAPI API, local vector indexing, a LangGraph evaluation workflow, SQLite persistence, sample material, tests, and optional Docker setup. The default `mock` mode is intended for local exploration and uses a simple keyword-based grading heuristic; configure a hosted LLM for model-generated questions and semantic answer evaluation. Run the tests and verify each feature before describing it as completed on a resume.

## Why this is more than a chatbot

The core learning loop is:

1. Retrieve relevant learning material using LangChain and ChromaDB.
2. Generate a technical interview question at a target difficulty.
3. Accept a student's answer.
4. Run a LangGraph workflow that retrieves evidence, evaluates the answer, and selects a next action.
5. Update topic mastery and save the attempt in SQLite.
6. Recommend targeted review, a similar question, or higher difficulty.

The application uses explicit workflow nodes and testable adaptation rules rather than relying on an unconstrained autonomous agent for every decision.

## Features

- Next.js + TypeScript frontend with overview, practice room, feedback, and knowledge library screens.
- FastAPI backend with interactive OpenAPI docs at `/docs`.
- PDF, TXT, and Markdown upload (maximum size controlled with `MAX_UPLOAD_MB`).
- Page-aware extraction for PDFs and chunk metadata for citations.
- Local Sentence Transformers embeddings and persistent Chroma vector store.
- LangChain retrieval and structured output integration with the OpenAI API via `langchain-openai`.
- LangGraph answer-evaluation flow: retrieve evidence → evaluate response → choose next action.
- SQLite persistence for uploaded material metadata, sessions, questions, attempts, and topic mastery.
- Transparent deterministic adaptation policy, with recent-score history and a moving-average mastery estimate.
- Bundled starter notes for OS, Networks, DBMS, and DSA; they are indexed when the retrieval pipeline first runs.
- API/unit tests for core adaptive decisions and basic endpoints.
- `AGENTS.md` with coding-agent instructions and rules for incremental development.

## Architecture

```mermaid
flowchart TD
    Student --> NextJS[Next.js + TypeScript]
    NextJS --> API[FastAPI]
    API --> Session[Session and question APIs]
    API --> RAG[LangChain RAG service]
    RAG --> Extract[PDF/TXT/MD extraction]
    Extract --> Split[Text chunking + metadata]
    Split --> Embeddings[Sentence Transformers embeddings]
    Embeddings --> Chroma[(ChromaDB vector index)]
    Session --> Graph[LangGraph evaluation workflow]
    Graph --> Retrieve[Retrieve supporting evidence]
    Retrieve --> Evaluate[Evaluate against a rubric]
    Evaluate --> Adapt[Choose next learning action]
    Session --> SQLite[(SQLite: sessions, attempts, mastery)]
    Adapt --> SQLite
    RAG --> Graph
```

### Main responsibilities

| Component | Responsibility |
|---|---|
| `frontend/app/page.tsx` | Topic selection, practice UI, answer feedback, material upload, progress summary |
| `backend/app/main.py` | API routes, validation, request orchestration |
| `backend/app/knowledge.py` | Document extraction, chunking, embedding index, retrieval, source metadata |
| `backend/app/questions.py` | Question generation and curated fallback question bank |
| `backend/app/workflow.py` | LangGraph workflow for evidence retrieval, answer evaluation, and adaptation decision |
| `backend/app/adaptive.py` | Deterministic difficulty and next-action policy |
| `backend/app/database.py` | SQLite persistence and mastery updates |
| `backend/seed_materials/` | Starter study material used by the initial knowledge base |

## Technology stack

- **Frontend:** TypeScript, React, Next.js
- **Backend:** Python, FastAPI, Pydantic
- **RAG:** LangChain, Sentence Transformers, ChromaDB
- **Agent/workflow orchestration:** LangGraph
- **LLM integration:** `langchain-openai` (optional hosted API)
- **Application persistence:** SQLite
- **Document extraction:** PyMuPDF
- **Testing:** pytest and FastAPI TestClient

Use Python 3.11 or 3.12 for the easiest setup with the AI/embedding dependencies. The first retrieval may download the Sentence Transformers model, which requires network access once. No GPU is required for the bundled embedding model, though indexing is faster on stronger hardware.

## Project structure

```text
preppilot-ai/
├── AGENTS.md
├── README.md
├── docker-compose.yml
├── backend/
│   ├── app/
│   │   ├── adaptive.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── knowledge.py
│   │   ├── llm.py
│   │   ├── main.py
│   │   ├── questions.py
│   │   ├── schemas.py
│   │   ├── topics.py
│   │   └── workflow.py
│   ├── seed_materials/
│   ├── tests/
│   ├── scripts/
│   │   └── evaluate_retrieval.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── app/
│   │   ├── globals.css
│   │   ├── layout.tsx
│   │   └── page.tsx
│   ├── .env.example
│   └── package.json
└── docs/
    └── evaluation-plan.md
```

## Run locally

### 1. Start the backend

From the project root:

```bash
cd backend
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux / WSL
source .venv/bin/activate
```

Install dependencies and configure environment variables:

```bash
pip install -r requirements.txt
cp .env.example .env
```

On Windows PowerShell, use `Copy-Item .env.example .env` instead of `cp` if needed. The default configuration is `LLM_PROVIDER=mock`, so you do not need a model API key to start. Launch the API from the `backend/` directory:

```bash
uvicorn app.main:app --reload --port 8000
```

Verify `http://localhost:8000/health` and open `http://localhost:8000/docs` for interactive API documentation.

**First RAG query:** The local embedding model `sentence-transformers/all-MiniLM-L6-v2` is downloaded on first retrieval. Keep network access available during the initial run. The Chroma index and SQLite database are stored under `backend/data/`.

### 2. Enable LLM-generated questions and answer evaluation (optional)

Edit `backend/.env`:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4.1-mini
```

Restart FastAPI after changing `.env`. Calls to a hosted model can cost money; review your provider's pricing and usage limits. In OpenAI mode, the retrieved excerpts and the student's answer are sent to the model provider as part of question generation/evaluation, so only use materials you are permitted to process that way. Never commit `.env` or expose the key in frontend code. If the provider is not configured, keep `LLM_PROVIDER=mock`.

### 3. Start the frontend

Open a second terminal:

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

PowerShell alternative for copying the environment file: `Copy-Item .env.example .env.local`.

Open `http://localhost:3000`. If the API URL is different, set `NEXT_PUBLIC_API_URL` in `frontend/.env.local` and restart Next.js.

### 4. Run tests

From the backend directory with the virtual environment active:

```bash
pytest -q
```

From the frontend directory:

```bash
npm run build
```

The frontend build requires installed Node dependencies. The first RAG operation requires the embedding model download. Test execution alone does not verify model quality or hosted-LLM behavior.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | API health and active provider mode |
| `GET` | `/api/topics` | Supported interview subjects |
| `GET` | `/api/materials` | List user-uploaded materials |
| `POST` | `/api/materials/upload` | Upload and index a PDF/TXT/Markdown file |
| `DELETE` | `/api/materials/{id}` | Remove an uploaded material from the vector index |
| `POST` | `/api/sessions/start` | Create a practice session and return its first question |
| `POST` | `/api/sessions/{id}/answer` | Evaluate an answer and update topic mastery |
| `POST` | `/api/sessions/{id}/next` | Generate the next question based on past performance |
| `GET` | `/api/sessions/{id}` | Read a session and its saved attempt history |
| `GET` | `/api/progress` | Get topic-level mastery and overall statistics |

## How adaptation works

The initial adaptation policy is intentionally explainable and testable:

- Low answer score or low estimated mastery → targeted review.
- Good answer and strong topic mastery → increase difficulty when possible.
- Otherwise → practise at a similar difficulty.

Mastery uses an exponential moving average, so new attempts influence the estimate while older attempts still contribute. The policy is a heuristic, not a scientifically validated measurement of interview readiness. The `mock` evaluator uses keyword overlap only and should be treated as a development mode, not a genuine semantic grade.

## Evaluation plan (important for a resume)

Do not present the application as a strong AI project based only on a working UI. Build a small, repeatable evaluation set and report what you actually measure:

1. **Retrieval quality:** Recall@k / hit rate against expected source documents or chunks for a set of test questions.
2. **Groundedness:** Manually check whether each important statement is supported by retrieved passages.
3. **Citation correctness:** Verify displayed source names and page numbers against the uploaded files.
4. **Grading consistency:** Give the same rubric a set of strong, partial, incorrect, concise, and verbose answers; inspect score stability and false positives.
5. **Adaptation correctness:** Unit-test the score/mastery thresholds and verify that weak areas receive targeted practice.
6. **Latency and cost:** Record end-to-end response time and provider usage for the same benchmark set.

See [`docs/evaluation-plan.md`](docs/evaluation-plan.md) for a starter benchmark plan. Run the retrieval check with `python -m app.scripts.evaluate_retrieval` from `backend/` after installing dependencies; it needs the local embedding model on first use.

## Limitations and next improvements

This is a single-user local MVP, not a production multi-user service. It currently has no authentication, no cloud deployment configuration, no streaming responses, and no voice interview support. Uploaded source files are kept under `backend/data/uploads/`; deleting an indexed material also attempts to remove the stored source file. Before deploying it for real users, add authentication, stricter upload scanning, transactional cleanup/reconciliation, and operational monitoring.

Good next improvements:

- Add authentication and per-user document/session authorization.
- Add an explicit material/source cleanup transaction and migration strategy.
- Add hybrid keyword + vector retrieval and an optional reranker.
- Add benchmark reports and RAG evaluation metrics.
- Add conversation/session resume and user-controlled data deletion.
- Deploy the frontend and backend separately, configure CORS, rate limits, upload scanning, secret management, monitoring, and backups.

## Resume bullet — only after you verify these features

> Built PrepPilot AI, a full-stack adaptive interview-preparation platform using Next.js, FastAPI, LangChain, LangGraph, ChromaDB, and SQLite; implemented source-grounded RAG over learning materials, structured answer evaluation, and mastery-based practice recommendations.

If you measure retrieval or grading quality, add the actual methodology and results to the bullet. Do not invent performance percentages or claim production readiness without evidence.

## Working with AI coding agents

The repository includes [`AGENTS.md`](AGENTS.md). Open the project in Codex, Cursor, Claude Code, or another repository-aware coding agent and ask it to inspect the repository, run the existing tests, and implement one improvement at a time. A good first follow-up task is to fix upload-file cleanup, add tests for invalid files, then add a proper retrieval evaluation script. Ask the agent to report every test/build it actually ran.
