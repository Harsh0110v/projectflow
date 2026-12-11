import time

from collections.abc import Callable
from typing import TypeVar

import httpx

from google.genai import errors

from app.config import settings

from app.ai.exceptions import (
    AIConfigurationError,
    AITimeoutError,
    AIRateLimitError,
    AIProviderError,
)


T = TypeVar("T")


def execute_with_retry(
    operation: Callable[[], T],
) -> T:

    max_retries = settings.gemini_max_retries

    for attempt in range(max_retries + 1):

        try:

            return operation()

        except (httpx.TimeoutException, TimeoutError):

            if attempt >= max_retries:

                raise AITimeoutError(
                    "The AI request timed out. Please try again."
                ) from None

        except errors.APIError as error:

            status_code = error.code

            if status_code in (400, 401, 403, 404):

                raise AIConfigurationError(
                    "The AI provider rejected the request. "
                    "Check the API configuration."
                ) from None

            if status_code == 429:

                raise AIRateLimitError(
                    "The AI usage limit has been reached. "
                    "Please try again later."
                ) from None

            if status_code not in (500, 502, 503, 504):

                raise AIProviderError(
                    "The AI provider could not process the request."
                ) from None

            if attempt >= max_retries:

                raise AIProviderError(
                    "The AI provider is temporarily unavailable."
                ) from None

        except httpx.RequestError:

            if attempt >= max_retries:

                raise AIProviderError(
                    "Unable to connect to the AI provider."
                ) from None

        delay = min(2 ** attempt, 8)

        time.sleep(delay)

    raise AIProviderError(
        "The AI request could not be completed."
    )