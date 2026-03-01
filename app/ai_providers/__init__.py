"""
Registry of available AI providers.

To add a new provider:
1. Create the provider file in this directory
2. Import the class here
3. Add it to PROVIDER_REGISTRY with its name key
"""
from app.ai_providers.base import AIProvider, AnalysisResult
from app.ai_providers.openai_provider import OpenAIProvider
from app.ai_providers.gemini_provider import GeminiProvider
from app.config import AI_PROVIDER


# Registry of available providers
# Key: value of AI_PROVIDER in .env
# Value: class that implements AIProvider
PROVIDER_REGISTRY: dict[str, type[AIProvider]] = {
    "openai": OpenAIProvider,
    "gemini": GeminiProvider,
}


def get_provider() -> AIProvider:
    """
    Instantiates and returns the AI provider configured in .env.

    Raises:
        ValueError: If AI_PROVIDER does not match any registered provider.
    """
    provider_class = PROVIDER_REGISTRY.get(AI_PROVIDER)
    if not provider_class:
        available = ", ".join(PROVIDER_REGISTRY.keys())
        raise ValueError(
            f"Provider '{AI_PROVIDER}' not found. "
            f"Available options: {available}"
        )
    return provider_class()


__all__ = ["AIProvider", "AnalysisResult", "get_provider"]
