# apex-ai

An experimental autonomous Python agent built with FastAPI that routes requests to a model on NVIDIA's hosted API, can fetch web content, gates major actions behind user approval, and runs a self-improvement loop, all exposed over HTTP and WebSocket interfaces.

## What it does

- Defines a FastAPI application in `main.py` with health, metrics (current and history), architecture, and permission-resolution endpoints, plus a WebSocket manager that broadcasts system logs and events to connected clients.
- Sends chat messages to an NVIDIA-hosted LLM through the OpenAI SDK (`core/ai_engine.py`), keeping an in-memory message history.
- Browses the web on demand: message keywords like "search", "fetch", "look up", or "http" trigger URL fetching in `core/internet.py`, and fetched content is injected into the LLM context with inline source citations.
- Requests human approval before major operations via `core/permissions.py`, surfaced through the `/api/permissions/pending` and `/api/permissions/resolve` endpoints.
- Runs a self-improvement engine (`core/self_improvement.py`) on startup and shutdown, with scheduled accuracy evaluation and a rebuild mechanism configured in `config.py` (evaluation interval, accuracy threshold, daily rebuild cap).
- Persists state through database initialization in `database.py` (SQLite via aiosqlite by default).

## Requirements

- Python 3
- The packages listed in `requirements.txt` (runtime imports include FastAPI, the OpenAI Python SDK, pydantic, and python-dotenv)
- A NVIDIA-compatible API key set as `NVIDIA_API_KEY` in `config.py`; the agent requires it to make model calls
- Network access for the URL-fetching feature

## Setup

Install the dependencies:

```
pip install -r requirements.txt
```

Create a `.env` file (or export the variables; `config.py` loads them via `dotenv`):

```
NVIDIA_API_KEY=your_key_here
```

Optional settings read by `config.py`: `NVIDIA_BASE_URL`, `NVIDIA_MODEL`, `DATABASE_URL`, `FRONTEND_URL`.

Run the server (the FastAPI application is defined in `main.py`, with startup/shutdown hooks in `lifespan`):

TODO: document the entry point

## Project layout

```
apex-ai/
├── main.py                  # FastAPI application and HTTP/WebSocket routes
├── config.py                # configuration read from environment / .env
├── database.py              # database initialization
├── requirements.txt
├── .gitignore
└── core/
    ├── ai_engine.py         # LLM chat logic against the NVIDIA API
    ├── internet.py          # web fetching / URL retrieval
    ├── metrics.py           # performance metrics tracking
    ├── permissions.py       # approval gating for actions
    ├── self_improvement.py  # self-evaluation and rebuild loop
    └── websocket_manager.py # WebSocket connection and broadcast handling
```

## Status

Experimental personal project. This is a work-in-progress agent scaffold rather than a released product; features, defaults, and interfaces may change or break, and parts of it (including the exact server entry point) are not fully documented.
