# SehatGuide KP: Health Licensing and Policy Reference

A multi-user RAG assistant that answers questions about healthcare licensing regulations and Khyber Pakhtunkhwa (KP) health policy. Every answer is drawn from the loaded documents and cites the file and page. When the documents do not cover a question, it says so instead of guessing.

> Informational use only. This is not legal or medical advice.

<!-- Add a screenshot of the interface here: ![SehatGuide KP](docs/screenshot.png) -->

## Features

- **User accounts**: sign up and sign in with email and password. Chats and memories belong to the account.
- **Secured API**: every chat, thread, and memory endpoint requires a signed token.
- **Collection routing**: a router sends each question to the licensing collection, the policy collection, both, the conversation history, or a polite refusal.
- **Query rewrite**: follow-ups such as "what documents are needed for that?" become standalone questions, and only when the question depends on earlier messages.
- **Hybrid retrieval**: dense vectors plus BM25 keyword vectors in Qdrant, followed by cross-encoder reranking.
- **Retrieval grading with retry**: weak results trigger a rewritten query and a wider search (at most 2 retries), then an honest "I don't know".
- **Cited answers**: file and page for every source, with the retrieved passage readable in the interface.
- **Session management**: create, list, search, rename, resume, delete, and export chats, with automatic titles.
- **Long-term memory**: user preferences and background carry across chats, with view and delete controls.
- **Fallback layers**: backup LLM, safe defaults when both models fail, retrieval errors treated as "no results", and a hard step limit.
- **Tracing**: every run is traced node by node in LangSmith.

## Architecture

```mermaid
flowchart TD
    B[Browser] --> AUTH[FastAPI: verify token and thread owner]
    AUTH --> M[load_memory]
    M --> R[rewrite]
    R --> RT{router}
    RT -->|search| RE[retrieve: hybrid + rerank]
    RE --> G{grade}
    G -->|good| A[answer with citations]
    G -->|weak, retries left| Q[retry_query] --> RE
    G -->|weak, no retries| N[no_answer]
    RT -->|history| H[chat_history]
    RT -->|none| O[out_of_scope]
```

| Data | Stored in |
|---|---|
| Documents (two collections) | Qdrant Cloud |
| User accounts (hashed passwords) | PostgreSQL, `users` table |
| Conversation state (per thread) | PostgreSQL, LangGraph checkpointer |
| User memories (per user) | PostgreSQL, LangGraph Store |
| Thread list, titles, owners | PostgreSQL, `threads` table |

## Tech stack

| Layer | Technology |
|---|---|
| Language and environment | Python 3.11, uv, requirements.txt |
| Orchestration | LangGraph and LangChain |
| LLM | OpenAI-compatible endpoint (OmniRoute) with a backup model |
| Embeddings | `BAAI/bge-base-en-v1.5` (768 dimensions, local) |
| Keyword search | Qdrant BM25 sparse vectors (FastEmbed) |
| Reranker | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| Vector database | Qdrant Cloud |
| Database | PostgreSQL with a psycopg connection pool |
| API | FastAPI, Uvicorn, Pydantic |
| Authentication | Argon2 password hashing, PyJWT tokens |
| Frontend | HTML, CSS, and vanilla JavaScript served by FastAPI |
| Observability | LangSmith |

## Setup

**Requirements:** Python 3.11, uv, a local PostgreSQL, a Qdrant Cloud cluster, and an OpenAI-compatible LLM endpoint.

```bash
git clone <your-repo-url>
cd work-assistant
uv venv --python 3.11
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
uv pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in the values:

| Variable | Meaning |
|---|---|
| `APP_DB_URL` | PostgreSQL connection URL |
| `QDRANT_URL`, `QDRANT_API_KEY` | Qdrant Cloud cluster |
| `LLM_API_KEY`, `BASE_URL` | LLM endpoint |
| `PRIMARY_MODEL`, `FALLBACK_MODEL` | Main and backup chat models |
| `EMBEDDING_MODEL`, `EMBEDDING_DIMENSION` | `BAAI/bge-base-en-v1.5` and `768` |
| `JWT_SECRET` | Token signing key, at least 32 characters |
| `ACCESS_TOKEN_MINUTES` | Token lifetime, default 60 |
| `ENV` | `dev` or `prod`. In `prod` the `/docs` page is hidden |
| `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT` | Tracing |
| `MAX_RETRIEVAL_RETRIES` | Optional, default 2 |

Generate a signing key with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Do not change the embedding model after loading data. That requires re-seeding every collection.

## Prepare data and run

Put your PDFs in `data/licensing_regulations/` and `data/health_policy_kpk/`. The folder names become the collection names.

```bash
python -m scripts.setup_checkpointer     # LangGraph tables
python -m scripts.setup_threads_table    # thread list table
python -m scripts.setup_users_table      # user accounts table
python -m scripts.seed_qdrant            # chunk, embed, and load both collections
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000, create an account, and ask a question. API docs are at http://127.0.0.1:8000/docs in `dev` mode.

## Web interface

- Sign in and create account screens
- Question, Answer, and Sources layout for each exchange
- Source tabs that open the retrieved passage, colored by document set
- Chat list with search, rename, delete, and relative times
- Memories panel to view and delete what the assistant remembers
- Copy answer, export chat to Markdown, retry after errors
- Keyboard shortcuts: `Ctrl K` for a new chat, `/` to focus the question box
- Light and dark themes that follow the system setting, and a mobile layout

## API

All endpoints are under `/api/v1`.

**Authentication (public)**

| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/signup` | Create an account, returns a token |
| POST | `/auth/login` | Sign in, returns a token |
| GET | `/auth/me` | Current user (needs a token) |

**Everything else needs `Authorization: Bearer <token>`**

| Method | Path | Purpose |
|---|---|---|
| POST | `/threads` | Create a chat |
| GET | `/threads` | List your chats |
| PATCH | `/threads/{id}` | Rename |
| DELETE | `/threads/{id}` | Delete a chat and its messages |
| GET | `/threads/{id}/messages` | Read the history |
| POST | `/threads/{id}/chat` | Ask a question, returns `answer` and `sources` |
| GET, DELETE | `/memories`, `/memories/{key}` | View and delete memories |

Requests without a valid token get a 401. A thread that belongs to another user returns a 404.

## Security

| Area | Measure |
|---|---|
| Passwords | Argon2 hashes, minimum 8 characters with a letter and a number |
| Login errors | One message for a wrong email or a wrong password |
| Timing | A dummy hash is verified for unknown emails |
| Brute force | 5 failed logins per 15 minutes per IP and email, 10 sign-ups per hour per IP |
| Tokens | Signed JWT with expiry, and the account must still exist and be active |
| Data isolation | Threads and memories are filtered by account ID |
| Headers | `nosniff`, no framing, no referrer, and a content security policy |
| Secrets | `.env` is ignored by Git, and the signing key is validated at startup |
| Docs page | Hidden when `ENV=prod` |

## Observability

Set the `LANGSMITH_*` variables and every graph run is traced automatically. A trace shows each node (load_memory, rewrite, router, retrieve, grade, answer, and the others), the prompts and outputs of each LLM call, the retrieved chunks, latency, and errors. Evaluation runs are tagged `eval` and named by question ID.

## Evaluation

- `scripts/run_eval.py` scores routing, retrieval hits, "I don't know" behavior, and citations.
- `scripts/run_ragas.py` is a RAGAS-style LLM-as-judge run (faithfulness, answer relevancy, context precision, context recall). It uses plain-text scoring because the free LLM endpoint rejects the structured output RAGAS requires.
- `scripts/test_failures.py` breaks the LLM or Qdrant on purpose and checks that nothing crashes.

Final judge scores after reranking and an adaptive number of chunks (3 for one collection, 5 for two):

| Metric | Score |
|---|---|
| Faithfulness | 0.97 |
| Answer relevancy | 0.98 |
| Context recall | 0.97 |
| Context precision | 0.52 |

Dense-only retrieval found the right source page for 85% of the first 10 test questions. Precision is capped near 0.33 for single-fact questions because a few chunks are always sent to the model. Judge scores come from a free LLM, so use them to compare changes, not as exact truth. The run history is in `docs/eval_log.md`.

## Project structure

```
app/
  api/          endpoints (auth, threads, memories) and request models
  auth/         password hashing, tokens, rate limiting, user storage, security dependency
  config/       settings and collection descriptions
  graph/        state, nodes, routing functions, graph builder
  memory/       long-term memory read and write
  rag/          embeddings, LLM, retriever, reranker
  sessions/     connection pool and thread storage
  static/       web interface (index.html, favicon.svg)
  main.py       FastAPI app, security headers, router registration
scripts/        setup, seeding, tests, evaluation
tests/eval/     evaluation questions
docs/           inventory and evaluation log
```

## Limitations

- English documents only. Urdu text and scanned PDFs are not handled.
- Answers cover only the loaded documents.
- The access token is kept in the browser tab's session storage. There are no refresh tokens, no token revocation on sign out, no email verification, and no password reset.
- The rate limiter runs inside one server process. Use a shared store such as Redis if you run several.
- The content security policy allows inline scripts and styles because the interface is a single file.
- Deploy behind HTTPS and set `ENV=prod`. Add HSTS at the proxy.
- Memory extraction depends on an LLM and can miss or mis-save facts.
- Source passages shown in the interface are the retrieved chunks, not the full page.

## Future work

Refresh tokens and sign-out revocation, email verification and password reset, streaming responses, more documents, Urdu support, an answer feedback button, and a supervisor with specialist agents.
