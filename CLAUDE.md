# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Telegram bot for staff of "Kopi Rindang" (fictional 3-outlet coffee chain in Bandung). It answers questions from 5 internal PDFs (RAG, codes RDG-01..RDG-05) and summarizes sales data from PostgreSQL (SQL). University final project (Big Data Lab Telkom University, Study Case 2). Code comments, docs, prompts and bot replies are in **Bahasa Indonesia**; keep new user-facing text and docstrings in Indonesian.

Module ownership (shows up as `TODO (A/B/C)` in code): **A** = `app/rag`, **B** = `app/sql`, **C** = `app/agent`, `app/telegram`, deploy.

## Commands

```bash
# Full stack (Postgres+pgvector and app on :8000)
cp .env.example .env
docker compose up -d --build
docker compose exec app python -m app.rag.ingest      # embed data/pdf/*.pdf into pgvector
docker compose exec app python -m scripts.set_webhook # needs PUBLIC_BASE_URL (e.g. ngrok https URL)

# Local dev: DB in Docker, app on host (set POSTGRES_HOST=localhost in .env)
docker compose up -d db
uvicorn app.main:app --reload

# Tests (pyproject sets testpaths=tests, pythonpath=.)
pytest
pytest tests/test_scenarios.py::test_router_stub_out_of_scope
pytest "tests/test_scenarios.py::test_scenario[SQL-1]"

# Reset DB after changing db/init/*.sql (init scripts only run on an empty volume)
docker compose down -v && docker compose up -d
```

No linter/formatter is configured. Tests are excluded from the Docker image (`.dockerignore`), so run pytest on the host. Webhook tests post without a secret header, so run them with `TELEGRAM_WEBHOOK_SECRET=` (empty) if it is set in a local `.env`. `test_scenario` calls the real agent (Sumopod LLM, costs a little) and skips when `SUMOPOD_API_KEY` is empty or the DB is down.

Production: `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build` (adds Caddy HTTPS on 80/443, hides DB/app ports; needs `DOMAIN` in `.env`).

## Architecture

Request flow: Telegram → `POST /telegram/webhook` (`app/telegram/webhook.py`, checks `X-Telegram-Bot-Api-Secret-Token`) → `app.agent.graph.ask(question, thread_id=str(chat_id))` run in a threadpool (graph is sync) → reply sent via `app/telegram/client.py` (httpx). If `TELEGRAM_BOT_TOKEN` is empty the reply is only logged, which is how tests exercise the webhook.

**LangGraph agent** (`app/agent/graph.py`): `START → router → {rag | sql | both (fan-out to rag+sql in parallel) | none} → answer → END`. `AgentState` carries `messages` (add_messages reducer), `route`, `rag_context`, `sql_context`; the rag/sql nodes write context strings and `answer_node` is meant to combine them with `SYSTEM_PROMPT` (`app/agent/prompts.py`) and message history via the LLM. The compiled graph is cached with `lru_cache` in `build_graph()`.

- **Router** (`app/agent/router.py`): `route_llm()` uses LLM structured output over the chat history; out-of-scope keywords (stok, laba, gaji, franchise) short-circuit to `none`, and the keyword `route()` is the fallback when the LLM call fails.
- **SQL node**: LLM tool calling over wrappers in `app/agent/sql_tools.py` (around module B's functions; adds totals per outlet, tie handling for top products, trimming long member histories).
- **Answer node**: when RAG context exists it uses structured output (answer + sources); sources are validated against retrieved chunk labels and appended as `Sumber: (RDG-0X, hal. N)`. Output is stripped of Markdown (Telegram messages are sent as plain text).
- **Memory** (`app/agent/memory.py`): `PostgresSaver` on `settings.psycopg_dsn`, keyed by `thread_id` = Telegram chat_id (falls back to `MemorySaver` if the DB is unreachable). `/reset` calls `reset_thread()`.
- **Telegram commands** (`app/telegram/commands.py`): single source for the command menu and replies; `scripts/set_webhook.py` registers webhook, commands, and descriptions.
- **LLM/embeddings** (`app/agent/llm.py`): Sumopod, an OpenAI-compatible API, used through `ChatOpenAI` / `OpenAIEmbeddings` with `base_url=SUMOPOD_BASE_URL`.

**RAG** (`app/rag`): `ingest.py` should load `data/pdf/*.pdf` per page, chunk, embed, and store in PGVector (langchain-postgres) collection `kopi_rindang_docs`. `retriever.retrieve()` returns `Evidence(doc_code, title, page, text)`; answers must cite document code and 1-based PDF page, e.g. `(RDG-02, hal. 2)`.

**SQL** (`app/sql`): SQLAlchemy engine in `db.py`; `tools.py` defines the tool signatures (`query_sales_summary`, `query_member_history`, `query_top_products`) over tables `produk`, `pelanggan`, `transaksi`. Queries run in a `READ ONLY` transaction; if `POSTGRES_RO_USER` is set, the tools connect as that user (`db/readonly_user.sql`).

**Config** (`app/config.py`): pydantic-settings reading `.env`, cached via `get_settings()`. Two DSNs: `database_url` (`postgresql+psycopg://`, for SQLAlchemy/langchain-postgres) and `psycopg_dsn` (plain `postgresql://`, for psycopg/PostgresSaver). In compose, the app service overrides `POSTGRES_HOST=db`.

**Data/DB**: PDFs (`data/pdf/`) and dataset files (`data/sql/`) are gitignored and shared out of band. `db/init/*.sql` runs in filename order on first DB start; `00_extensions.sql` enables pgvector, and schema/seed are expected as `10_schema.sql`, `20_seed.sql`.

## Business rules for SQL answers (from the brief)

- Count transactions with `COUNT(DISTINCT` receipt/nota number`)`, not row count.
- Exclude cancelled (`dibatalkan`) and `refund` transactions from sales; only status "selesai" counts.
- Data covers only 1 Aug – 31 Oct 2026. There is no stock, cost, or profit data: such questions must be answered as unavailable, never invented.
- Validation reference figures: 29 active products, 56 active members, 479 completed transactions, revenue Rp25.711.800 (Aug–Oct 2026).

## Test scenarios

`tests/test_scenarios.py` holds the 10 required scenarios (3 RAG, 4 SQL, 1 combined, 1 follow-up, 1 not-found) with expected answers; `CHECKS` lists substrings each answer must contain, and `test_scenario_count` enforces the category mix. Keep `tests/scenarios.md` (report table with actual results/evidence) in sync with `SCENARIOS`.

## Git rules

- Every commit must be authored and committed as `Adisonsmn <adisonsmn07@gmail.com>`, and Adisonsmn must be the only contributor: no `Co-Authored-By`, `Claude-Session`, or other attribution trailers in commit messages, and no "Generated with Claude Code" lines in PR descriptions. A local `.git/hooks/commit-msg` hook strips such trailers and rejects other author identities.
- Remote: `origin` = https://github.com/Adisonsmn/chatbot-kopirindang.git
