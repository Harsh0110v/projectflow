import logging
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
logger = logging.getLogger(__name__)


def execute_with_retry(operation: Callable[[], T]) -> T:
    max_retries = settings.gemini_max_retries

    for attempt in range(max_retries + 1):
        try:
            return operation()

        except (httpx.TimeoutException, TimeoutError):
            failure = AITimeoutError(
                "The AI request timed out. Please try again."
            )

        except errors.APIError as error:
            status = error.code

            if status in (400, 401, 403, 404):
                raise AIConfigurationError(
                    "The AI provider rejected the request. Check the API configuration."
                ) from None

            if status == 429:
                raise AIRateLimitError(
                    "The AI usage limit has been reached. Please try again later."
                ) from None

            if status not in (500, 502, 503, 504):
                raise AIProviderError(
                    "The AI provider could not process the request."
                ) from None

            failure = AIProviderError(
                "The AI provider is temporarily unavailable."
            )

        except httpx.RequestError:
            failure = AIProviderError(
                "Unable to connect to the AI provider."
            )

        if attempt == max_retries:
            raise failure from None

        delay = min(2 ** attempt, 8)
        logger.warning(
            "AI retry %s/%s in %s seconds",
            attempt + 1, max_retries, delay,
        )
        time.sleep(delay)

    raise AIProviderError("The AI request could not be completed.")