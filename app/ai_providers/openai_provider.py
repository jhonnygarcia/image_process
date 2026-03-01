"""
AI provider using OpenAI GPT-4o-mini (vision).

Recommended model: gpt-4o-mini
- Cost: ~$0.003 USD per image
- Supports: JPG, PNG, WebP, GIF
- Maximum size: 20MB
"""
import base64
from openai import OpenAI
from app.ai_providers.base import AIProvider, AnalysisResult
from app.config import OPENAI_API_KEY, OPENAI_MODEL, get_prompt


class OpenAIProvider(AIProvider):
    """OpenAI provider implementation with vision models."""

    PROVIDER_NAME = "openai"

    def __init__(self) -> None:
        if not OPENAI_API_KEY:
            raise ValueError(
                "OPENAI_API_KEY is not configured. "
                "Add your API key to the .env file"
            )
        self.client = OpenAI(api_key=OPENAI_API_KEY)
        self.model = OPENAI_MODEL

    def analyze_image(self, image_bytes: bytes, language: str) -> AnalysisResult:
        """
        Sends the image to OpenAI and retrieves the main object + description.

        Uses detail='low' to reduce costs for images that don't require
        high-resolution analysis. Change to 'high' if you need greater precision.
        """
        image_b64 = base64.standard_b64encode(image_bytes).decode("utf-8")
        image_url = f"data:image/jpeg;base64,{image_b64}"

        # Call 1: main object
        main_object = self._get_main_object(image_url, language)

        # Call 2: moderate description
        description = self._get_description(image_url, language)

        return AnalysisResult(
            main_object=main_object,
            description=description,
            model_used=self.model,
            provider=self.PROVIDER_NAME,
        )

    def _get_main_object(self, image_url: str, language: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": get_prompt("system", language)},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {"url": image_url, "detail": "low"},
                        },
                        {"type": "text", "text": get_prompt("main_object", language)},
                    ],
                },
            ],
            max_tokens=50,
            temperature=0.2,
        )
        return response.choices[0].message.content.strip()

    def _get_description(self, image_url: str, language: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": get_prompt("system", language)},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {"url": image_url, "detail": "low"},
                        },
                        {"type": "text", "text": get_prompt("description", language)},
                    ],
                },
            ],
            max_tokens=300,
            temperature=0.5,
        )
        return response.choices[0].message.content.strip()
