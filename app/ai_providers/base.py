"""
Abstract base class for all AI providers.

To add a new provider:
1. Create a new file in this directory (e.g.: claude_provider.py)
2. Extend AIProvider and implement the analyze_image() method
3. Register it in PROVIDER_REGISTRY at the end of this file
4. Change AI_PROVIDER in .env to the name you registered
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class AnalysisResult:
    """Standardized result of an image analysis."""
    main_object: str
    description: str
    model_used: str
    provider: str


class AIProvider(ABC):
    """
    Interface that all AI providers must implement.
    Ensures business logic is independent of the provider.
    """

    @abstractmethod
    def analyze_image(self, image_bytes: bytes, language: str) -> AnalysisResult:
        """
        Analyzes an image and returns the main object and its description.

        Args:
            image_bytes: Binary content of the image.
            language: ISO 639-1 language code for the response (e.g.: "es", "en").

        Returns:
            AnalysisResult with main_object, description, model_used and provider.

        Raises:
            ValueError: If the image bytes are invalid.
            RuntimeError: If the provider API fails.
        """
        ...
