# Image Analysis App — Implementation Plan

## Summary

Web application that analyzes images using AI to:
1. Identify the **main object** in the image
2. Generate a **moderate description** (one paragraph) of its content
3. Expose both a **web interface** and a **REST API**

---

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | **FastAPI** + Uvicorn |
| Frontend | **HTML + TailwindCSS CDN** (Jinja2 templates) |
| Main AI | **OpenAI GPT-4o-mini** (vision) |
| Database | **SQLite** via SQLAlchemy |
| Configuration | `.env` + centralized `config.py` |

---

## Project Structure

```
ImagesProcess/
├── app/
│   ├── main.py                    # FastAPI app + UI routes + API routes
│   ├── config.py                  # Centralized configuration
│   ├── database.py                # SQLite connection + SQLAlchemy
│   ├── models.py                  # ImageAnalysis model
│   ├── ai_providers/
│   │   ├── __init__.py
│   │   ├── base.py                # Abstract AIProvider class
│   │   ├── openai_provider.py     # OpenAI GPT-4o-mini implementation
│   │   └── gemini_provider.py     # Gemini implementation (stub ready to use)
│   ├── services/
│   │   └── image_analyzer.py      # Orchestrates image analysis
│   └── templates/
│       ├── index.html             # Main page (upload + result)
│       └── history.html           # Analysis history
├── uploads/                       # Configurable directory for images
├── .env                           # API keys + configs (DO NOT commit to git)
├── .env.example                   # Template without secrets
├── requirements.txt
└── PLAN.md                        # This file
```

---

## Environment Variables (`.env`)

```env
# Active AI provider
AI_PROVIDER=openai             # "openai" | "gemini" | "claude"

# OpenAI
OPENAI_API_KEY=sk-...
AI_MODEL=gpt-4o-mini

# Google Gemini (for when the switch is made)
# GEMINI_API_KEY=...
# AI_MODEL=gemini-1.5-flash

# Response language (ISO 639-1 code)
RESPONSE_LANGUAGE=es           # "es" | "en" | "fr" | "pt" etc.

# Storage
UPLOAD_DIR=./uploads
DATABASE_URL=sqlite:///./analysis.db
```

---

## Endpoints

### Web Interface

| Method | Route | Description |
|---|---|---|
| `GET` | `/` | Main page with image upload |
| `GET` | `/history` | Analysis history with pagination |
| `POST` | `/analyze` | Processes image and shows result in UI |

### REST API

| Method | Route | Description |
|---|---|---|
| `POST` | `/api/v1/analyze` | Receives image, returns JSON with analysis |
| `GET` | `/api/v1/history` | Paginated history in JSON |
| `GET` | `/api/v1/history/{id}` | Detail of a specific analysis |

---

## API JSON Response

```json
{
  "id": 42,
  "main_object": "Domestic cat",
  "description": "The image shows a short-haired tabby cat resting on a wooden surface. The natural lighting highlights the brown and black tones of its coat, while its relaxed posture suggests a calm and domestic setting.",
  "language": "en",
  "model_used": "gpt-4o-mini",
  "provider": "openai",
  "image_filename": "abc123.jpg",
  "image_path": "uploads/abc123.jpg",
  "created_at": "2026-03-01T10:00:00"
}
```

---

## AI Provider Architecture

The design uses the **Strategy** pattern to allow switching providers without modifying business logic.

### Abstract base class (`base.py`)

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass
class AnalysisResult:
    main_object: str
    description: str
    model_used: str
    provider: str

class AIProvider(ABC):
    @abstractmethod
    def analyze_image(self, image_bytes: bytes, language: str) -> AnalysisResult:
        pass
```

### Adding a new provider

1. Create `app/ai_providers/new_provider.py`
2. Extend `AIProvider` and implement `analyze_image()`
3. Register in `config.py` inside the `PROVIDERS` dict
4. Change `AI_PROVIDER=new_provider` in `.env`

**Without touching the business logic or endpoints.**

---

## Prompt Configuration (`config.py`)

Prompts are editable without modifying the logic:

```python
PROMPTS = {
    "system": "You are an assistant specialized in visual image analysis.",
    "main_object": (
        "Analyze this image and identify the main object or element "
        "that stands out the most. Respond ONLY with the name of the object, "
        "without additional explanations. Respond in {language}."
    ),
    "description": (
        "Describe in a moderate paragraph (3-5 sentences) the content of "
        "this image. Focus on the main element, its context and "
        "any relevant detail. Respond in {language}."
    ),
}
```

---

## Web Interface (TailwindCSS)

### `index.html`
- Drag & drop zone to upload image
- Image preview before submitting
- Analysis button
- Loading spinner while AI processes
- Result card with:
  - Analyzed image
  - Main object label
  - Generated description
  - Model and language used
  - Link to history

### `history.html`
- Grid with: thumbnail, detected object, date, model
- Basic pagination
- Link to view full detail of each analysis

---

## Cost Estimate (GPT-4o-mini)

| Daily volume | Estimated cost/day |
|---|---|
| 100 images | ~$0.30 USD |
| 1,000 images | ~$3.00 USD |
| 10,000 images | ~$30.00 USD |

> Cost based on ~$0.003 USD per image (image tokens + response tokens).
> To further reduce costs: use `low` resolution in the OpenAI API.

---

## Dependencies (`requirements.txt`)

```
fastapi
uvicorn[standard]
openai
google-generativeai   # For Gemini (future)
sqlalchemy
python-multipart
python-dotenv
jinja2
Pillow
aiofiles
```

---

## How to Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment variables
cp .env.example .env
# Edit .env with your OPENAI_API_KEY

# 3. Run the server
uvicorn app.main:app --reload

# 4. Open in browser
# http://localhost:8000
```

---

## Design Decisions

| Decision | Rationale |
|---|---|
| FastAPI over Flask | Native async support, automatic validation, free Swagger docs |
| GPT-4o-mini | Best cost/performance ratio for vision at scale |
| SQLite for demo | No external dependencies, easy to migrate to Postgres later |
| Strategy pattern for providers | Switching provider = 1 line in `.env` |
| TailwindCSS CDN | No build tools, ready for demo immediately |
| Prompts in `config.py` | Fine-tuning without touching business logic |

---

*Last updated: 2026-03-01*
