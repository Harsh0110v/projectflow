from pydantic import BaseModel

from app.ai.client import (
    is_ai_configured,
    get_ai_model,
)

from app.ai.generator import (
    generate_structured_response,
)

from app.ai.exceptions import AIServiceError


class ConnectionResponse(BaseModel):

    status: str

    message: str

    capabilities: list[str]


def main():

    print("ProjectFlow AI Connection Test")
    print("=" * 50)

    if not is_ai_configured():

        print("FAILED: Gemini API key is missing.")

        return 1

    print(f"Model: {get_ai_model()}")

    print("Provider: Google Gemini")

    print("Sending structured AI request...")

    try:

        response = generate_structured_response(
            prompt=(
                "Return status as 'success', "
                "a short connection confirmation message, "
                "and a list containing three capabilities: "
                "task generation, project planning, "
                "and structured JSON generation."
            ),
            response_model=ConnectionResponse,
            system_instruction=(
                "You are a connection testing assistant. "
                "Follow the required response structure."
            ),
        )

        print("\nValidated AI Response")
        print("-" * 50)

        print(
            response.model_dump_json(indent=2)
        )

        if response.status != "success":

            print("\nFAILED: Unexpected response status.")

            return 1

        print("\nAI connection test passed.")

        return 0

    except AIServiceError as error:

        print(f"\nFAILED: {error}")

        return 1


if __name__ == "__main__":

    raise SystemExit(main())