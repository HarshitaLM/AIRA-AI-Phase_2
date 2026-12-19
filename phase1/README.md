# Phase 1 — AIRA (With External LLM API)

This folder preserves the original **Phase 1** implementation (Python FastAPI + OpenAI-compatible SDK + SQLite logging) for comparison and GitHub submission alongside Phase 2.

> **Important:** Phase 2 (`../phase2/`, `../server.js`, `../frontend/`) does **not** import, call, or depend on anything in `phase1/` and runs 100% offline with zero external APIs.

## How to Run Phase 1 (Requires Internet & API Key)
1. Copy `.env.example` to `.env` and fill in `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, and optional `LLM_FALLBACK_MODEL`.
2. From the repository root:
   ```bash
   pip install fastapi uvicorn openai python-dotenv pydantic
   uvicorn phase1.backend.main:app --reload --port 8000
   ```
3. Open `http://localhost:8000`.
