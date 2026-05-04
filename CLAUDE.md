# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Project Helper is a tool that clones GitHub repositories, analyzes their code using an LLM, and generates Chinese-language architecture reports. It also provides a Q&A interface for asking follow-up questions about the analyzed code. The backend is Python/FastAPI, the frontend is Vue 3 + Vite.

## Commands

### Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev        # Dev server with HMR, proxies /api to 127.0.0.1:8000
npm run build      # Production build to frontend/dist/
```

When `frontend/dist/` exists, FastAPI serves it as static files alongside the API on a single port.

## Architecture

### Backend (FastAPI + SQLAlchemy async)

- `main.py` — App factory with lifespan hook that creates DB tables and `CLONE_DIR`. Serves frontend static files if `frontend/dist/` exists.
- `config.py` — Reads `DATABASE_URL` (SQLite), `CLONE_DIR`, and NewAPI credentials/env vars (`NEWAPI_API_KEY`, `NEWAPI_BASE_URL`, `NEWAPI_MODEL`).
- `database.py` — Single table `projects` (id, repo_url, repo_name, repo_url_hash, report_md, created_at). Uses async SQLAlchemy with aiosqlite.
- `models.py` — Pydantic request/response schemas (AnalysisStartRequest, QaAskRequest, ProgressEvent, ReportResponse, HistoryItem).
- `routes_analysis.py` — `POST /api/analysis/start` streams SSE progress events (clone → scan → analyze → done/error). Checks DB cache via `repo_url_hash` (MD5 of repo URL) before cloning. `GET /api/analysis/history` and `GET /api/analysis/report/{hash}` serve cached results.
- `routes_qa.py` — `POST /api/qa/ask` streams SSE tokens from the LangChain agent. Resolves cloned repo path from `repo_url_hash` prefix matching in `CLONE_DIR`.
- `analysis_engine.py` — `analyze_project()` builds file context from key files (README, package.json, entry points like main.py/index.js), sends a Chinese system prompt to the LLM, returns a structured markdown report.
- `qa_engine.py` — `answer_question()` creates a LangChain agent with 3 tools bound to the repo: `read_source_file`, `search_code` (grep), `list_directory`. Uses `astream_events` for token-level SSE streaming.
- `github_clone.py` — `clone_repo()` does shallow clones (`depth=1`) to `CLONE_DIR/{owner}_{repo}_{hash[:8]}`. `get_file_tree()` walks the repo skipping hidden dirs and common build output dirs. `read_file()` enforces `MAX_FILE_SIZE` (100KB). `url_to_hash()` produces MD5 of the repo URL.

### Frontend (Vue 3 + Vue Router)

- `main.js` — Router setup with 3 routes: `/` (HomeView), `/analysis/:hash` (AnalysisView), `/qa/:hash` (QaView).
- `HomeView.vue` — Input for repo URL, triggers analysis via EventSource SSE, shows progress bar. Lists analysis history.
- `AnalysisView.vue` — Renders the markdown report via `marked` + `highlight.js`.
- `QaView.vue` — Chat interface with message history, streams answers via EventSource SSE.
- `vite.config.js` — Proxies `/api` to `http://127.0.0.1:8000` in dev mode.

### Data Flow

1. User pastes a GitHub URL → `POST /api/analysis/start` (SSE)
2. Backend checks SQLite cache → if miss, shallow clone to `CLONE_DIR`
3. `get_file_tree()` scans project → `_build_file_context()` extracts key files → LLM generates markdown report
4. Report saved to `projects` table, returned via SSE `done` event
5. Q&A: `POST /api/qa/ask` resolves repo by hash → LangChain agent uses grep/file-read/dir-list tools → streams tokens via SSE

### Key Design Decisions

- **Cache by URL hash**: `MD5(repo_url)` serves as both the DB cache key and the directory name suffix, avoiding re-cloning/re-analyzing.
- **SSE for all async operations**: Both analysis progress and Q&A responses use `text/event-stream` so the frontend renders incrementally.
- **LLM abstraction**: Uses OpenAI-compatible API (NewAPI) configured entirely via env vars — model-agnostic design.
- **LangChain agent for Q&A**: Code-aware agent that reads actual source files rather than relying solely on the analysis report.
