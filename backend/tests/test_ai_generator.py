from unittest.mock import Mock, patch

import pytest

from pydantic import BaseModel

from app.ai.generator import generate_structured_response

from app.ai.exceptions import (
    AIEmptyResponseError,
    AIInvalidResponseError,
    AIProviderError,
)


class SampleResponse(BaseModel):

    title: str

    tasks: list[str]


@pytest.fixture
def mock_ai_client():

    client = Mock()

    client.models.generate_content.return_value = Mock(
        text=(
            '{"title": "Sample Project", '
            '"tasks": ["Planning", "Development"]}'
        )
    )

    with patch(
        "app.ai.generator.create_ai_client",
        return_value=client,
    ):

        with patch(
            "app.ai.generator.get_ai_model",
            return_value="gemini-3.5-flash-lite",
        ):

            yield client


def test_valid_structured_response(mock_ai_client):

    result = generate_structured_response(
        prompt="Create a sample project.",
        response_model=SampleResponse,
    )

    assert isinstance(result, SampleResponse)

    assert result.title == "Sample Project"

    assert len(result.tasks) == 2


def test_correct_model_is_used(mock_ai_client):

    generate_structured_response(
        prompt="Create a project.",
        response_model=SampleResponse,
    )

    arguments = (
        mock_ai_client.models.generate_content.call_args.kwargs
    )

    assert arguments["model"] == "gemini-3.5-flash-lite"


def test_prompt_is_forwarded(mock_ai_client):

    generate_structured_response(
        prompt="Build a task management platform.",
        response_model=SampleResponse,
    )

    arguments = (
        mock_ai_client.models.generate_content.call_args.kwargs
    )

    assert (
        arguments["contents"]
        == "Build a task management platform."
    )


def test_json_response_configuration(mock_ai_client):

    generate_structured_response(
        prompt="Create a project.",
        response_model=SampleResponse,
    )

    config = (
        mock_ai_client.models.generate_content
        .call_args.kwargs["config"]
    )

    assert config.response_mime_type == "application/json"

    assert config.response_schema is not None


def test_system_instruction_is_forwarded(mock_ai_client):

    generate_structured_response(
        prompt="Create a project.",
        response_model=SampleResponse,
        system_instruction="You are a project planner.",
    )

    config = (
        mock_ai_client.models.generate_content
        .call_args.kwargs["config"]
    )

    assert (
        config.system_instruction
        == "You are a project planner."
    )


@pytest.mark.parametrize(
    "prompt",
    ["", " ", "\n"],
)
def test_empty_prompt_is_rejected(mock_ai_client, prompt):

    with pytest.raises(ValueError):

        generate_structured_response(
            prompt=prompt,
            response_model=SampleResponse,
        )

    mock_ai_client.models.generate_content.assert_not_called()


@pytest.mark.parametrize(
    "response_text",
    [None, "", "   "],
)
def test_empty_ai_response(mock_ai_client, response_text):

    mock_ai_client.models.generate_content.return_value.text = (
        response_text
    )

    with pytest.raises(AIEmptyResponseError):

        generate_structured_response(
            prompt="Create a project.",
            response_model=SampleResponse,
        )

    mock_ai_client.close.assert_called_once()


def test_invalid_json_response(mock_ai_client):

    mock_ai_client.models.generate_content.return_value.text = (
        "This is not JSON"
    )

    with pytest.raises(AIInvalidResponseError):

        generate_structured_response(
            prompt="Create a project.",
            response_model=SampleResponse,
        )

    mock_ai_client.close.assert_called_once()


def test_missing_required_fields(mock_ai_client):

    mock_ai_client.models.generate_content.return_value.text = (
        '{"title": "Sample Project"}'
    )

    with pytest.raises(AIInvalidResponseError):

        generate_structured_response(
            prompt="Create a project.",
            response_model=SampleResponse,
        )


def test_incorrect_field_types(mock_ai_client):

    mock_ai_client.models.generate_content.return_value.text = (
        '{"title": "Sample Project", "tasks": 123}'
    )

    with pytest.raises(AIInvalidResponseError):

        generate_structured_response(
            prompt="Create a project.",
            response_model=SampleResponse,
        )


def test_client_closed_after_success(mock_ai_client):

    generate_structured_response(
        prompt="Create a project.",
        response_model=SampleResponse,
    )

    mock_ai_client.close.assert_called_once()


def test_client_closed_after_provider_failure(mock_ai_client):

    mock_ai_client.models.generate_content.side_effect = (
        AIProviderError("Simulated provider failure")
    )

    with pytest.raises(AIProviderError):

        generate_structured_response(
            prompt="Create a project.",
            response_model=SampleResponse,
        )

    mock_ai_client.close.assert_called_once()