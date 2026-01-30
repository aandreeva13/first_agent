# Customer Support Bot

A Flask-based order tracking system used in the workshop lab **“Refactoring the Smart Customer Support Bot”**.

This repo now includes a refactor into a modular **“Anatomy of an Agent”** architecture:

- [`support_bot/planner.py`](support_bot/planner.py:1) — Planner
- [`support_bot/context_builder.py`](support_bot/context_builder.py:1) — ContextBuilder (“RAG” over [`products.json`](products.json))
- [`support_bot/executor.py`](support_bot/executor.py:1) — Executor (tool calls)
- [`support_bot/reporter.py`](support_bot/reporter.py:1) — Reporter (draft formatting)
- [`support_bot/critic.py`](support_bot/critic.py:1) — Critic (final review pass)

Governance:
- [`support_bot/safety_guard.py`](support_bot/safety_guard.py:1) — Safety Guard (tool allowlist + basic PII redaction)
- [`support_bot/memory_manager.py`](support_bot/memory_manager.py:1) — Memory Manager (in-memory + optional JSON persistence)

- [`support_bot/run_manager.py`](support_bot/run_manager.py:1) — RunManager/Core Loop (orchestration)
- [`support_bot/core_types.py`](support_bot/core_types.py:1) — connective tissue (`PlanStep`, `ToolResult`, `RunState`)

## Features

- **Order Management**: View order status, tracking information, and delivery details
- **Product Catalog**: Browse available products with specifications and pricing
- **Search Functionality**: Search orders by customer name or email
- **Web Interface**: User-friendly UI for interacting with the system
- **REST API**: Tool endpoints + a new chat endpoint powered by the refactored agent

## Prerequisites

- Python 3.10+ recommended
- pip (Python package manager)

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Create `.env` from [`.env.example`](.env.example:1)

   Required env vars for LLM integration:
   - `OPENAI_API_KEY`
   - `OPENAI_BASE_URL` (optional; for OpenAI-compatible providers)
   - `OPENAI_MODEL` (optional)

## Run

### Web UI + API

```bash
python app.py
```

- UI: `http://localhost:5000`
- New chat endpoint: `POST /api/chat` with JSON: `{"message": "track order 12345"}`

### CLI (refactored)

```bash
python main.py
```

## Tests

```bash
pytest -q
```

## License

This project is provided as-is for educational and demonstration purposes.
