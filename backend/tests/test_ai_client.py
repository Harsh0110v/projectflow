from unittest.mock import patch

import pytest

from pydantic import SecretStr

from app.ai.client import (
    is_ai_configured,
    get_ai_model,
    create_ai_client,
)

from app.ai.exceptions import AIConfigurationError

from app.config import settings


def test_ai_configured_with_api_key(monkeypatch):

    monkeypatch.setattr(
        settings,
        "gemini_api_key",
        SecretStr("test-api-key"),
    )

    assert is_ai_configured() is True


def test_ai_not_configured_without_api_key(monkeypatch):

    monkeypatch.setattr(
        settings,
        "gemini_api_key",
        None,
    )

    assert is_ai_configured() is False


def test_ai_not_configured_with_empty_key(monkeypatch):

    monkeypatch.setattr(
        settings,
        "gemini_api_key",
        SecretStr(""),
    )

    assert is_ai_configured() is False


def test_ai_not_configured_with_whitespace_key(monkeypatch):

    monkeypatch.setattr(
        settings,
        "gemini_api_key",
        SecretStr("   "),
    )

    assert is_ai_configured() is False


def test_get_configured_model(monkeypatch):

    monkeypatch.setattr(
        settings,
        "gemini_model",
        "gemini-3.5-flash-lite",
    )

    assert get_ai_model() == "gemini-3.5-flash-lite"


def test_model_name_is_trimmed(monkeypatch):

    monkeypatch.setattr(
        settings,
        "gemini_model",
        "  gemini-3.5-flash-lite  ",
    )

    assert get_ai_model() == "gemini-3.5-flash-lite"


def test_empty_model_raises_configuration_error(monkeypatch):

    monkeypatch.setattr(
        settings,
        "gemini_model",
        "",
    )

    with pytest.raises(AIConfigurationError):

        get_ai_model()


def test_client_requires_api_key(monkeypatch):

    monkeypatch.setattr(
        settings,
        "gemini_api_key",
        None,
    )

    with pytest.raises(AIConfigurationError):

        create_ai_client()


def test_client_uses_configured_api_key(monkeypatch):

    monkeypatch.setattr(
        settings,
        "gemini_api_key",
        SecretStr("test-api-key"),
    )

    with patch("app.ai.client.genai.Client") as mock_client:

        result = create_ai_client()

        assert result is mock_client.return_value

        assert (
            mock_client.call_args.kwargs["api_key"]
            == "test-api-key"
        )


def test_client_uses_configured_timeout(monkeypatch):

    monkeypatch.setattr(
        settings,
        "gemini_api_key",
        SecretStr("test-api-key"),
    )

    monkeypatch.setattr(
        settings,
        "gemini_timeout_seconds",
        15.0,
    )

    with patch("app.ai.client.genai.Client") as mock_client:

        create_ai_client()

        options = mock_client.call_args.kwargs["http_options"]

        assert options.timeout == 15000


def test_sdk_automatic_retries_disabled(monkeypatch):

    monkeypatch.setattr(
        settings,
        "gemini_api_key",
        SecretStr("test-api-key"),
    )

    with patch("app.ai.client.genai.Client") as mock_client:

        create_ai_client()

        options = mock_client.call_args.kwargs["http_options"]

        assert options.retry_options.attempts == 1