"""
AI provider using Google Gemini (stub ready to activate).

To activate:
1. Install: pip install google-generativeai
2. Add GEMINI_API_KEY in .env
3. Change AI_PROVIDER=gemini in .env

Recommended model: gemini-1.5-flash
- Very affordable, comparable to GPT-4o-mini
- Supports: JPG, PNG, WebP, GIF, HEIC
"""
import base64
from app.ai_providers.base import AIProvider, AnalysisResult
from app.config import GEMINI_API_KEY, GEMINI_MODEL, get_prompt


class GeminiProvider(AIProvider):
    """Google Gemini provider implementation with vision."""

    PROVIDER_NAME = "gemini"

    def __init__(self) -> None:
        if not GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY is not configured. "
                "Add your API key to the .env file"
            )
        try:
            import google.generativeai as genai
            genai.configure(api_key=GEMINI_API_KEY)
            self.model = genai.GenerativeModel(GEMINI_MODEL)
            self.model_name = GEMINI_MODEL
        except ImportError as exc:
            raise ImportError(
                "google-generativeai is not installed. "
                "Run: pip install google-generativeai"
            ) from exc

    def analyze_image(self, image_bytes: bytes, language: str) -> AnalysisResult:
        """Sends the image to Gemini and retrieves the main object + description."""
        import google.generativeai as genai

        image_part = {
            "mime_type": "image/jpeg",
            "data": base64.standard_b64encode(image_bytes).decode("utf-8"),
        }

        main_object = self._get_main_object(image_part, language, genai)
        description = self._get_description(image_part, language, genai)

        return AnalysisResult(
            main_object=main_object,
            description=description,
            model_used=self.model_name,
            provider=self.PROVIDER_NAME,
        )

    def _get_main_object(self, image_part: dict, language: str, genai) -> str:
        prompt = get_prompt("main_object", language)
        response = self.model.generate_content([image_part, prompt])
        return response.text.strip()

    def _get_description(self, image_part: dict, language: str, genai) -> str:
        prompt = get_prompt("description", language)
        response = self.model.generate_content([image_part, prompt])
        return response.text.strip()
