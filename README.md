# Document Processing System

**Backend engineering portfolio project** · Python · FastAPI · SQLModel · SQLite · asyncio · pytest

A REST API for asynchronous text-file processing, with persisted jobs, explicit state transitions, cooperative cancellation, restart recovery, and automated tests. The implementation deliberately favors understandable architecture and defensible engineering trade-offs over unnecessary infrastructure.

**What this project demonstrates**
- **API design:** request/response schemas, validation, error handling, and interactive OpenAPI documentation.
- **Async workflows:** concurrent background tasks, progress reporting, and cooperative stop.
- **State consistency:** a centralized transition model, persistent results, and restart recovery.
- **Engineering judgment:** documented trade-offs, known limitations, tests, and transparent AI-assisted development.

**Start here:** [Quick evaluation](#quick-evaluation-flow) · [Architecture](#architecture-summary) · [API endpoints](#endpoint-summary) · [Tests](#running-tests) · [Trade-offs](#limitations-and-trade-offs) · [AI usage disclosure](AI_USAGE.txt)

> **Scope:** a single-process technical challenge, not a distributed production service. The summaries are deterministic heuristics—not LLM-generated medical or semantic summaries.

---

## Project Overview

This system exposes a REST API that lets clients **start**, **stop**, **track**, **list**, and **retrieve results** for background document-processing jobs. Each job reads `.txt` files from a directory, computes statistics (words, lines, characters, frequent words), generates a heuristic summary, and persists the results to a SQLite database.

The project is intentionally minimal. Every design choice favours **simplicity, clarity, and auditability** over abstraction or scalability. It is designed to be easy to read, easy to modify, and easy to defend in a technical interview.

---

## Architecture Summary

```
app/
├── main.py              ← FastAPI application entry point
├── core/                ← Configuration, DB engine, lifespan, logging
├── api/routes/          ← HTTP route handlers (thin controllers)
├── domain/              ← Enums and state machine (single source of truth)
├── models/              ← SQLModel database tables
├── schemas/             ← Pydantic request/response models
├── repositories/        ← DB access wrappers (no business logic)
├── runtime/             ← In-memory registry of active asyncio tasks
├── services/            ← Business logic and orchestration
└── utils/               ← File and text helper functions
```

**Layer responsibilities:**

| Layer | Does | Does NOT |
|---|---|---|
| API routes | Parse HTTP, call services, format responses | Contain business logic or DB queries |
| Services | Orchestrate business logic, validate, coordinate | Handle HTTP concerns |
| Repositories | Execute DB reads/writes | Contain business rules |
| Domain | Define states and valid transitions | Access the database |
| Runtime | Track active asyncio tasks and stop events | Persist anything |

### Why intentionally simple?

- **No Celery/Redis/RabbitMQ**: asyncio tasks are sufficient for a single-process system. Adding a broker would increase operational complexity with no benefit at this scale.
- **No async DB driver**: SQLite is in-process; there's no network I/O to await. A synchronous engine is simpler and works correctly.
- **No repository base classes**: Two concrete repository modules with plain functions are easier to read than an inheritance hierarchy.
- **No separate file_results table**: Per-file data is stored as JSON in a TEXT column. For a challenge project the simplicity vastly outweighs the normalization benefit.

---

## Setup Instructions

### Quick start on Windows

Run:

```bat
Init_Back.bat
```

The script creates the virtual environment if needed, installs dependencies, starts the FastAPI server, and prints the Swagger UI URL.

### Prerequisites

- Python 3.11+
- pip

### Installation

```bash
cd document-processing-system
python -m venv venv

# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

### Configuration

Copy `.env.example` to `.env` and adjust values if needed:

```bash
cp .env.example .env
```

### Add input files

Place `.txt` files in the `input_files/` directory (or specify a custom directory when starting a process).

---

## Quick Evaluation Flow

1. Place one or more `.txt` files inside `input_files/`.
2. Start the backend, or run `Init_Back.bat` on Windows.
3. Open Swagger UI at `http://127.0.0.1:8000/docs`.
4. Call `POST /process/start` (leave `input_dir` empty to use `input_files/` by default).
5. Copy the returned `process_id`.
6. Poll `GET /process/status/{process_id}` until the process reaches `COMPLETED`, `STOPPED`, or `FAILED`.
7. Call `GET /process/results/{process_id}` to inspect the generated statistics, top words, and summary.

---

## Running the Application

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

---

## Running Tests

```bash
pytest tests/ -v
```

Tests use a temporary in-memory SQLite database and temporary input files, so they don't affect the real data.

---

## Endpoint Summary

| Method | Path | Purpose |
|---|---|---|
| POST | `/process/start` | Create and launch a processing job |
| POST | `/process/stop/{process_id}` | Request cooperative stop |
| GET | `/process/status/{process_id}` | Poll status and progress |
| GET | `/process/list` | List all processes |
| GET | `/process/results/{process_id}` | Retrieve computed results |

See [API_DOCS.md](API_DOCS.md) for detailed endpoint documentation.

---
### Input model

The API processes all `.txt` files found inside `input_dir`.
It does not upload files through Swagger UI.

`batch_size` controls **how many files are processed per batch**, not how many files are selected.

To process a single document, place only one `.txt` file in the target directory.

---

## State Model

Processes follow this state machine:

```
PENDING ──→ RUNNING ──→ COMPLETED
  │  ↘        │  ↘
  │   FAILED   │   PAUSED ──→ RUNNING
  │            │     ↓   ↘
  ↓            ↓   STOPPED  FAILED
STOPPED     STOPPED / FAILED
```

### States

| State | Meaning |
|---|---|
| PENDING | Record created, async task not yet running |
| RUNNING | Actively processing files |
| PAUSED | Temporarily halted (domain-supported, no API endpoint) |
| COMPLETED | All files processed successfully |
| FAILED | Unrecoverable error or interrupted by restart |
| STOPPED | User-requested cooperative stop honored |

### Allowed Transitions

- **PENDING** → RUNNING, STOPPED, FAILED
- **RUNNING** → PAUSED, COMPLETED, FAILED, STOPPED
- **PAUSED** → RUNNING, STOPPED, FAILED
- **COMPLETED** → *(terminal)*
- **FAILED** → *(terminal)*
- **STOPPED** → *(terminal)*

All transitions are validated by a single state machine module (`app/domain/state_machine.py`). No other module decides whether a transition is valid.

---

## Heuristic Summary

Summaries are generated at two levels, without LLMs or NLP libraries:

### Per-file summary
Each processed file gets a brief extractive summary built from three sentences:
1. The **first sentence** (opening context).
2. A **middle sentence** (the one closest to the center of the text).
3. The **last sentence** (closing context).

If the file has 3 or fewer sentences, all of them are included as-is.

### Global summary
The global `summary_text` in the results provides an overview of the entire collection by listing the first sentence of each processed file:

```
First sentence of each file:
- sample_1.txt: The Python programming language was created by Guido van Rossum...
- sample_2.txt: Software architecture refers to the high-level structure...
- sample_3.txt: Asynchronous programming is a paradigm that allows...
```

Both levels are reasonable, explainable, and traceable – a reviewer can understand exactly which sentences were selected and why.

---

## Runtime Registry and Cooperative Stop

When a process is started:
1. An `asyncio.Event` (the stop signal) is created.
2. An `asyncio.Task` is created for the processing coroutine.
3. Both are stored in the in-memory `ProcessRegistry`.

When a stop is requested:
1. The API sets the stop event via the registry.
2. The worker checks `stop_event.is_set()` between batches.
3. If set, the worker saves partial results, transitions to STOPPED, and exits.
4. The worker unregisters itself from the registry on exit.

This is **cooperative stop**, not abrupt cancellation. The worker decides when to stop, ensuring data integrity.

---

## Restart Recovery

On application startup, the lifespan handler:
1. Creates database tables (idempotent).
2. Scans for processes in PENDING or RUNNING state.
3. Marks them as FAILED with the message: *"Process interrupted by application restart"*.

This prevents "zombie" processes from appearing as active when the asyncio tasks that drove them no longer exist.

---

## Limitations and Trade-offs

| Decision | Trade-off |
|---|---|
| SQLite | Single-writer; not suitable for multi-instance deployment |
| Sync DB engine | Blocks the event loop briefly during DB calls; acceptable for SQLite's microsecond latency |
| JSON in TEXT columns | No relational queries on per-file data; acceptable for read-back-only use |
| In-memory registry | Lost on restart; combined with startup recovery this is safe |
| Basic stopword list | English-only, limited set; sufficient for a challenge project |
| No pause/resume endpoint | PAUSED is modeled in the domain but not exposed via API (spec says only 5 endpoints) |
| Heuristic summary | Not "AI-quality"; good enough to be useful and fully explainable |



## Manual Validation Performed

In addition to the automated test suite, the main API flows were manually validated through Swagger UI:

- starting a process,
- polling process status,
- listing processes,
- requesting cooperative stop,
- retrieving results,
- verifying that the summary behavior matched the intended design after correction.

---

## Development Process and AI Transparency

This repository is a personal technical challenge demonstrating design, integration, and verification decisions. AI coding assistants were used during development; their roles, limits, and the reasoning behind design decisions are documented in [AI_USAGE.txt](AI_USAGE.txt). All technical claims should be evaluated against the code and tests rather than the generated output alone.
