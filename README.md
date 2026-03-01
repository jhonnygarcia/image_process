# AGENTS.md — ImagesProcess

Developer and agentic coding reference for the ImagesProcess project.
A FastAPI + Python 3.12 service that accepts image uploads and analyzes them with pluggable AI providers (OpenAI / Gemini).

---

## Project Layout

```
ImagesProcess/
├── app/
│   ├── main.py               # FastAPI app: all routes (UI + REST API)
│   ├── config.py             # Env loading, settings, centralized PROMPTS dict
│   ├── database.py           # SQLAlchemy engine, session factory, init_db()
│   ├── models.py             # ORM model: ImageAnalysis
│   ├── ai_providers/
│   │   ├── __init__.py       # PROVIDER_REGISTRY + get_provider() factory
│   │   ├── base.py           # Abstract AIProvider + AnalysisResult dataclass
│   │   ├── openai_provider.py
│   │   └── gemini_provider.py
│   ├── services/
│   │   └── image_analyzer.py # Orchestration: validate → save → analyze → persist
│   └── templates/            # Jinja2 HTML templates (TailwindCSS via CDN)
├── uploads/                  # Runtime image storage (UUID-named .jpg files)
├── analysis.db               # SQLite database (auto-created on startup)
├── .env                      # Active secrets — never commit
├── .env.example              # Template for all env vars
├── requirements.txt          # Python dependencies
└── PLAN.md                   # Architecture and design decision documentation
```

---

## Environment Setup

```bash
# 1. Create and activate virtual environment (uv is preferred)
uv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows

# 2. Install dependencies
uv pip install -r requirements.txt
# or: pip install -r requirements.txt

# 3. Configure secrets
cp .env.example .env
# Edit .env and fill in your API keys
```

**Required environment variables** (see `.env.example` for full list):

| Variable | Description |
|---|---|
| `AI_PROVIDER` | `openai` or `gemini` |
| `OPENAI_API_KEY` | OpenAI secret key (if using OpenAI) |
| `OPENAI_MODEL` | Default: `gpt-4o-mini` |
| `GEMINI_API_KEY` | Google Gemini secret key (if using Gemini) |
| `GEMINI_MODEL` | Default: `gemini-2.0-flash-lite` |
| `RESPONSE_LANGUAGE` | ISO 639-1 code, e.g. `es`, `en` |
| `UPLOAD_DIR` | Path to image storage, default `./uploads` |
| `DATABASE_URL` | SQLAlchemy URL, default `sqlite:///./analysis.db` |
| `APP_HOST` | Bind host, default `0.0.0.0` |
| `APP_PORT` | Bind port, default `8000` |
| `APP_DEBUG` | `true` / `false` |

---

## Build / Run Commands

```bash
# Development server with auto-reload
uvicorn app.main:app --reload

# Production server
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Run via Python entry point (calls uvicorn.run() internally)
python -m app.main
```

Interactive API docs are available at `http://localhost:8000/docs` (Swagger) and `/redoc`.

---

## Lint / Format Commands

No linting or formatting tools are currently configured. When adding them, the recommended stack for this Python 3.12 project is:

```bash
# Recommended tools to add
pip install ruff mypy

# Lint + auto-fix
ruff check . --fix

# Format
ruff format .

# Type checking
mypy app/
```

Until configured, follow the existing style manually (see Code Style section below).

---

## Test Commands

No test suite exists yet. When adding tests, use pytest with httpx:

```bash
pip install pytest httpx pytest-asyncio

# Run all tests
pytest

# Run a single test file
pytest tests/test_routes.py -v

# Run a single test function
pytest tests/test_routes.py::test_analyze_endpoint -v

# Run with coverage
pytest --cov=app tests/
```

**Recommended test structure** when adding tests:

```python
# tests/test_routes.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/")
    assert response.status_code == 200
```

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Upload form UI |
| `POST` | `/analyze` | Upload image → HTML result page |
| `GET` | `/history` | Paginated analysis history UI |
| `POST` | `/api/analyze` | Upload image → JSON response |
| `GET` | `/api/history` | Paginated history → JSON |

---

## Code Style Guidelines

### Language and Runtime

- **Python 3.12** — use modern syntax throughout.
- Use `str | None` union syntax (PEP 604), **not** `Optional[str]`.
- Use `dict[str, str]`, `list[int]`, `set[str]` built-in generics (PEP 585), **not** `Dict`, `List`, `Set` from `typing`.

### Imports

Organize in three groups, separated by a blank line, in this order:

```python
# 1. Standard library
import os
import uuid
from pathlib import Path

# 2. Third-party
from fastapi import FastAPI, UploadFile
from sqlalchemy.orm import Session

# 3. Local / relative
from app.config import settings
from app.models import ImageAnalysis
```

### Naming Conventions

| Construct | Convention | Example |
|---|---|---|
| Functions and variables | `snake_case` | `analyze_image`, `file_bytes` |
| Classes | `PascalCase` | `OpenAIProvider`, `AnalysisResult` |
| Constants (module-level) | `UPPER_SNAKE_CASE` | `PROVIDER_REGISTRY`, `UPLOAD_DIR` |
| Class-level constants | `UPPER_SNAKE_CASE` | `PROVIDER_NAME = "openai"` |
| Private helpers | `_snake_case` | `_validate_extension`, `_save_image` |

### Docstrings

Every module, class, and public function gets a docstring. Use Google style:

```python
def analyze_image(file: UploadFile, db: Session) -> dict:
    """Validate, save, and analyze an uploaded image.

    Args:
        file: The uploaded image file from the request.
        db: SQLAlchemy database session.

    Returns:
        A dict with keys: filename, analysis, provider, language.

    Raises:
        ValueError: If the file type is invalid or the image is too large.
        RuntimeError: If the AI provider API call fails.
    """
```

### Type Annotations

All function signatures must have full type annotations — parameters and return types:

```python
def get_provider(name: str) -> type[AIProvider]:
    ...

def _normalize_to_jpeg(image_bytes: bytes) -> bytes:
    ...
```

### Error Handling

- Raise `ValueError` for user-facing validation errors (wrong file type, missing key, bad input).
- Raise `RuntimeError` for infrastructure/API failures.
- In FastAPI route handlers: catch `ValueError` → return HTTP 422; catch `Exception` → return HTTP 500 or redirect with `?error=<message>`.
- Avoid bare `except:` — use `except Exception as e:` and log or handle `e`. The only exception is silent fallbacks in low-level helpers where failure has a safe default.

```python
try:
    result = await provider.analyze_image(image_bytes)
except ValueError as e:
    raise HTTPException(status_code=422, detail=str(e))
except Exception as e:
    raise HTTPException(status_code=500, detail="Analysis failed")
```

### Section Separators

Use Unicode line banners to separate logical sections within a file:

```python
# ─────────────────────────────────────────────
# Database helpers
# ─────────────────────────────────────────────
```

### FastAPI Patterns

- Use `Depends(get_db)` for database session injection.
- Use `UploadFile = File(...)` for required file uploads.
- Use `Form(default=None)` for optional form fields.
- Apply `response_class=HTMLResponse` on UI routes that return templates.
- Register startup logic with `@app.on_event("startup")`.

### SQLAlchemy Patterns

- Use the classic `declarative_base()` + `sessionmaker` pattern (see `app/database.py`).
- Use a generator-based `get_db()` with `try/finally` to guarantee session cleanup.
- Add a `to_dict()` method on every ORM model for clean JSON serialization.

### AI Provider Pattern (Strategy)

All AI providers implement the `AIProvider` ABC from `app/ai_providers/base.py`:

```python
class MyProvider(AIProvider):
    PROVIDER_NAME = "myprovider"

    async def analyze_image(self, image_bytes: bytes, language: str) -> AnalysisResult:
        ...
```

Register in `app/ai_providers/__init__.py`:

```python
PROVIDER_REGISTRY: dict[str, type[AIProvider]] = {
    "openai": OpenAIProvider,
    "gemini": GeminiProvider,
    "myprovider": MyProvider,   # add here
}
```

Switch providers by setting `AI_PROVIDER=myprovider` in `.env` — no code changes required.

### Prompts

All AI prompt strings live in the `PROMPTS` dict in `app/config.py`. Edit prompts there; do not hardcode them in provider files.

---

## Key Design Decisions

| Decision | Rationale |
|---|---|
| Strategy pattern for AI providers | Swap providers via env var without code changes |
| SQLite default | Zero-config for development and small deployments |
| TailwindCSS via CDN | Eliminates Node.js build tooling |
| Centralized `PROMPTS` dict | Prompt tuning requires no provider file edits |
| `uv` for venv/install | Faster than pip; compatible with standard `requirements.txt` |
