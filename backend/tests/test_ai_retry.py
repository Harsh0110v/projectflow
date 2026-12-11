from unittest.mock import Mock, patch

import httpx
import pytest

from google.genai import errors

from app.ai.retry import execute_with_retry

from app.ai.exceptions import (
    AIConfigurationError,
    AITimeoutError,
    AIRateLimitError,
    AIProviderError,
)

from app.config import settings


@pytest.fixture(autouse=True)
def configure_retries(monkeypatch):

    monkeypatch.setattr(
        settings,
        "gemini_max_retries",
        2,
    )


def make_api_error(status_code):

    error_class = (
        errors.ClientError
        if status_code < 500
        else errors.ServerError
    )

    return error_class(
        status_code,
        {
            "error": {
                "code": status_code,
                "message": "Simulated API error",
                "status": "TEST_ERROR",
            }
        },
    )


def test_successful_operation():

    operation = Mock(return_value="success")

    result = execute_with_retry(operation)

    assert result == "success"

    operation.assert_called_once()


def test_timeout_then_success():

    operation = Mock(
        side_effect=[
            httpx.ReadTimeout("Request timed out"),
            "success",
        ]
    )

    with patch("app.ai.retry.time.sleep") as sleep:

        result = execute_with_retry(operation)

    assert result == "success"

    assert operation.call_count == 2

    sleep.assert_called_once_with(1)


def test_timeout_retries_exhausted():

    operation = Mock(
        side_effect=httpx.ReadTimeout("Request timed out")
    )

    with patch("app.ai.retry.time.sleep"):

        with pytest.raises(AITimeoutError):

            execute_with_retry(operation)

    assert operation.call_count == 3


def test_rate_limit_does_not_retry():

    operation = Mock(
        side_effect=make_api_error(429)
    )

    with patch("app.ai.retry.time.sleep") as sleep:

        with pytest.raises(AIRateLimitError):

            execute_with_retry(operation)

    operation.assert_called_once()

    sleep.assert_not_called()


@pytest.mark.parametrize(
    "status_code",
    [400, 401, 403, 404],
)
def test_configuration_errors_do_not_retry(status_code):

    operation = Mock(
        side_effect=make_api_error(status_code)
    )

    with patch("app.ai.retry.time.sleep") as sleep:

        with pytest.raises(AIConfigurationError):

            execute_with_retry(operation)

    operation.assert_called_once()

    sleep.assert_not_called()


@pytest.mark.parametrize(
    "status_code",
    [500, 502, 503, 504],
)
def test_transient_server_errors_are_retried(status_code):

    operation = Mock(
        side_effect=[
            make_api_error(status_code),
            "success",
        ]
    )

    with patch("app.ai.retry.time.sleep"):

        result = execute_with_retry(operation)

    assert result == "success"

    assert operation.call_count == 2


def test_server_error_retries_exhausted():

    operation = Mock(
        side_effect=make_api_error(503)
    )

    with patch("app.ai.retry.time.sleep"):

        with pytest.raises(AIProviderError):

            execute_with_retry(operation)

    assert operation.call_count == 3


def test_network_error_then_success():

    operation = Mock(
        side_effect=[
            httpx.ConnectError("Connection failed"),
            "success",
        ]
    )

    with patch("app.ai.retry.time.sleep"):

        result = execute_with_retry(operation)

    assert result == "success"

    assert operation.call_count == 2


def test_network_error_retries_exhausted():

    operation = Mock(
        side_effect=httpx.ConnectError("Connection failed")
    )

    with patch("app.ai.retry.time.sleep"):

        with pytest.raises(AIProviderError):

            execute_with_retry(operation)

    assert operation.call_count == 3


def test_exponential_backoff():

    operation = Mock(
        side_effect=[
            make_api_error(503),
            make_api_error(503),
            "success",
        ]
    )

    with patch("app.ai.retry.time.sleep") as sleep:

        result = execute_with_retry(operation)

    assert result == "success"

    delays = [
        call.args[0]
        for call in sleep.call_args_list
    ]

    assert delays == [1, 2]


def test_zero_retries(monkeypatch):

    monkeypatch.setattr(
        settings,
        "gemini_max_retries",
        0,
    )

    operation = Mock(
        side_effect=make_api_error(503)
    )

    with patch("app.ai.retry.time.sleep") as sleep:

        with pytest.raises(AIProviderError):

            execute_with_retry(operation)

    operation.assert_called_once()

    sleep.assert_not_called()


def test_unexpected_api_error():

    operation = Mock(
        side_effect=make_api_error(418)
    )

    with pytest.raises(AIProviderError):

        execute_with_retry(operation)

    operation.assert_called_once()