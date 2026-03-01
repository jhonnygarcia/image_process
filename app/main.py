"""
FastAPI application — UI routes and REST API.

UI Endpoints:
  GET  /              → Main page (upload + result)
  GET  /history       → Analysis history
  POST /analyze       → Processes image and redirects with result

REST API Endpoints:
  POST /api/v1/analyze        → Receives image, returns JSON
  GET  /api/v1/history        → Paginated history in JSON
  GET  /api/v1/history/{id}   → Detail of a single analysis
"""
import os
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile, Depends, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.config import APP_HOST, APP_PORT, APP_DEBUG, UPLOAD_DIR, RESPONSE_LANGUAGE, LANGUAGE_NAMES
from app.database import get_db, init_db
from app.models import ImageAnalysis
from app.services.image_analyzer import analyze_image, get_history

# ─────────────────────────────────────────────
# Initialization
# ─────────────────────────────────────────────
app = FastAPI(
    title="Image Analysis API",
    description="Analyzes images with AI to identify objects and generate descriptions.",
    version="1.0.0",
)

# Jinja2 Templates
templates = Jinja2Templates(directory="app/templates")

# Serve static files (uploaded images)
upload_path = Path(UPLOAD_DIR)
upload_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


@app.on_event("startup")
def on_startup():
    """Initializes the database when the application starts."""
    init_db()


# ─────────────────────────────────────────────
# Web Interface (UI) Routes
# ─────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
def index(request: Request, result_id: int | None = None, error: str | None = None, db: Session = Depends(get_db)):
    """Main page with the upload form and the result of the latest analysis."""
    result = None
    if result_id:
        result = db.query(ImageAnalysis).filter(ImageAnalysis.id == result_id).first()

    return templates.TemplateResponse("index.html", {
        "request": request,
        "result": result,
        "error": error,
        "languages": LANGUAGE_NAMES,
        "current_language": RESPONSE_LANGUAGE,
    })


@app.post("/analyze", response_class=HTMLResponse)
async def analyze_ui(
    request: Request,
    file: UploadFile = File(...),
    language: str = Form(default=None),
    db: Session = Depends(get_db),
):
    """
    Processes the image uploaded from the web form and redirects
    to the main page with the result.
    """
    try:
        file_bytes = await file.read()
        record = analyze_image(
            file_bytes=file_bytes,
            filename=file.filename or "image.jpg",
            db=db,
            language=language or RESPONSE_LANGUAGE,
        )
        return RedirectResponse(url=f"/?result_id={record.id}", status_code=303)
    except ValueError as e:
        return RedirectResponse(url=f"/?error={str(e)}", status_code=303)
    except Exception as e:
        error_msg = f"Error analyzing image: {str(e)}"
        return RedirectResponse(url=f"/?error={error_msg}", status_code=303)


@app.get("/history", response_class=HTMLResponse)
def history_ui(
    request: Request,
    page: int = 1,
    db: Session = Depends(get_db),
):
    """Analysis history page with pagination."""
    data = get_history(db=db, page=page, per_page=12)
    return templates.TemplateResponse("history.html", {
        "request": request,
        **data,
    })


# ─────────────────────────────────────────────
# REST API Routes
# ─────────────────────────────────────────────

@app.post("/api/v1/analyze")
async def analyze_api(
    file: UploadFile = File(...),
    language: str | None = None,
    db: Session = Depends(get_db),
):
    """
    Analyzes an image and returns the result as JSON.

    - **file**: Image to analyze (JPG, PNG, WebP, GIF — max 20MB)
    - **language**: ISO language code for the response (optional, default: configured in .env)
    """
    try:
        file_bytes = await file.read()
        record = analyze_image(
            file_bytes=file_bytes,
            filename=file.filename or "image.jpg",
            db=db,
            language=language,
        )
        return JSONResponse(content=record.to_dict(), status_code=200)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing image: {str(e)}")


@app.get("/api/v1/history")
def history_api(
    page: int = 1,
    per_page: int = 10,
    db: Session = Depends(get_db),
):
    """
    Returns the paginated analysis history.

    - **page**: Page number (default: 1)
    - **per_page**: Records per page (default: 10, max: 100)
    """
    per_page = min(per_page, 100)  # Cap maximum per page
    data = get_history(db=db, page=page, per_page=per_page)
    return {
        **data,
        "items": [item.to_dict() for item in data["items"]],
    }


@app.get("/api/v1/history/{analysis_id}")
def history_detail_api(
    analysis_id: int,
    db: Session = Depends(get_db),
):
    """Returns the detail of a specific analysis by ID."""
    record = db.query(ImageAnalysis).filter(ImageAnalysis.id == analysis_id).first()
    if not record:
        raise HTTPException(status_code=404, detail=f"Analysis {analysis_id} not found.")
    return record.to_dict()


# ─────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=APP_HOST, port=APP_PORT, reload=APP_DEBUG)
