"""
Centralized application configuration.

To switch AI provider: set AI_PROVIDER in the .env file
To edit prompts: modify the PROMPTS dict in this file
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────────
# AI Provider
# ─────────────────────────────────────────────
AI_PROVIDER: str = os.getenv("AI_PROVIDER", "openai")

# OpenAI
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# Google Gemini
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

# Active model based on provider
AI_MODEL_MAP: dict[str, str] = {
    "openai": OPENAI_MODEL,
    "gemini": GEMINI_MODEL,
}

def get_active_model() -> str:
    return AI_MODEL_MAP.get(AI_PROVIDER, OPENAI_MODEL)

# ─────────────────────────────────────────────
# Language
# ─────────────────────────────────────────────
RESPONSE_LANGUAGE: str = os.getenv("RESPONSE_LANGUAGE", "es")

LANGUAGE_NAMES: dict[str, str] = {
    "es": "Spanish",
    "en": "English",
    "fr": "français",
    "pt": "português",
    "de": "Deutsch",
    "it": "italiano",
    "zh": "中文",
    "ja": "日本語",
}

def get_language_name(code: str) -> str:
    return LANGUAGE_NAMES.get(code, code)

# ─────────────────────────────────────────────
# Storage
# ─────────────────────────────────────────────
UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")
DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./analysis.db")
MAX_FILE_SIZE_MB: int = 20  # Maximum image size limit in MB
ALLOWED_EXTENSIONS: set[str] = {"jpg", "jpeg", "png", "webp", "gif"}

# ─────────────────────────────────────────────
# Server
# ─────────────────────────────────────────────
APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT: int = int(os.getenv("APP_PORT", "8000"))
APP_DEBUG: bool = os.getenv("APP_DEBUG", "true").lower() == "true"

# ─────────────────────────────────────────────
# AI Prompts
# Edit these prompts to adjust behavior without touching business logic
# Available placeholder: {language} → replaced with the configured language
# ─────────────────────────────────────────────
PROMPTS: dict[str, str] = {
    "system": (
        "You are an assistant specialized in visual image analysis. "
        "Your responses are precise, concise and helpful."
    ),
    "main_object": (
        "Analyze this image and identify the main object, person, animal or element "
        "that stands out visually the most. "
        "Respond ONLY with the name of the object in {language}, "
        "without explanations or additional punctuation. "
        "Example of a valid response: 'Domestic cat' or 'Eiffel Tower'."
    ),
    "description": (
        "Describe in a moderate paragraph (between 3 and 5 sentences) the content "
        "of this image. Mention the main element, its visual context, "
        "relevant colors and any detail that adds meaning. "
        "Respond in {language}."
    ),
}

def get_prompt(key: str, language_code: str | None = None) -> str:
    """
    Returns a prompt with the language interpolated.

    Args:
        key: Prompt key in PROMPTS ("system", "main_object", "description")
        language_code: ISO language code. Uses RESPONSE_LANGUAGE if not provided.
    """
    lang_code = language_code or RESPONSE_LANGUAGE
    lang_name = get_language_name(lang_code)
    template = PROMPTS.get(key, "")
    return template.format(language=lang_name)
