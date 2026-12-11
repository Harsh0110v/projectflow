from google import genai
from google.genai import types

from app.config import settings

from app.ai.exceptions import AIConfigurationError


def is_ai_configured() -> bool:

    if settings.gemini_api_key is None:
        return False

    api_key = settings.gemini_api_key.get_secret_value()

    return bool(api_key.strip())


def get_ai_model() -> str:

    model = settings.gemini_model.strip()

    if not model:

        raise AIConfigurationError(
            "AI model is not configured."
        )

    return model


def create_ai_client() -> genai.Client:

    if not is_ai_configured():

        raise AIConfigurationError(
            "AI provider is not configured."
        )

    api_key = settings.gemini_api_key.get_secret_value()

    timeout_ms = int(
        settings.gemini_timeout_seconds * 1000
    )

    return genai.Client(
        api_key=api_key.strip(),
        http_options=types.HttpOptions(
            timeout=timeout_ms,
            retry_options=types.HttpRetryOptions(
                attempts=1,
            ),
        ),
    )