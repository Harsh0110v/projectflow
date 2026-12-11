from typing import TypeVar

from google.genai import types

from pydantic import BaseModel, ValidationError

from app.ai.client import (
    create_ai_client,
    get_ai_model,
)

from app.ai.retry import execute_with_retry

from app.ai.exceptions import (
    AIEmptyResponseError,
    AIInvalidResponseError,
)


ResponseModel = TypeVar(
    "ResponseModel",
    bound=BaseModel,
)


def generate_structured_response(
    prompt: str,
    response_model: type[ResponseModel],
    system_instruction: str | None = None,
) -> ResponseModel:

    if not prompt.strip():

        raise ValueError(
            "AI prompt cannot be empty."
        )

    model = get_ai_model()

    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        response_mime_type="application/json",
        response_schema=response_model,
        temperature=0.2,
        max_output_tokens=4096,
    )

    client = create_ai_client()

    try:

        response = execute_with_retry(
            lambda: client.models.generate_content(
                model=model,
                contents=prompt,
                config=config,
            )
        )

        response_text = response.text

        if not response_text or not response_text.strip():

            raise AIEmptyResponseError(
                "The AI provider returned an empty response."
            )

        try:

            return response_model.model_validate_json(
                response_text
            )

        except ValidationError:

            raise AIInvalidResponseError(
                "The AI response did not match "
                "the required structure."
            ) from None

    finally:

        client.close()