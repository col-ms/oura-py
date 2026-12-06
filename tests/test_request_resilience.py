"""Tests for timeouts, retry/backoff behavior, and typed error mapping."""

from unittest.mock import Mock, patch

import pytest
import requests

from oura_py.client.oura_client import OuraClient
from oura_py.client.request_manager import RequestManager
from oura_py.constants import MAX_RETRIES
from oura_py.data.exceptions import (
    OuraAuthenticationException,
    OuraNotFoundException,
    OuraPyException,
    OuraRateLimitException,
    OuraRequestException,
    OuraResponseException,
    OuraServerException,
    OuraTimeoutException,
)


@pytest.fixture
def manager():
    return RequestManager(
        client_id="client_id",
        token={"access_token": "test_token"},
        max_retries=2,
    )


def make_response(status_code, *, reason="OK", json_data=None, headers=None):
    response = Mock(status_code=status_code, reason=reason)
    response.ok = 200 <= status_code < 300
    response.content = b'{"data": []}'
    response.json.return_value = json_data if json_data is not None else {"data": []}
    response.headers = headers or {}
    return response


def test_timeout_is_forwarded_to_session(manager):
    with patch.object(manager._session, "request") as mock_request:
        mock_request.return_value = make_response(200)
        manager.get("test_endpoint")
        assert mock_request.call_args.kwargs["timeout"] == manager._timeout


def test_custom_timeout_is_used():
    manager = RequestManager(
        client_id="client_id",
        token={"access_token": "test_token"},
        timeout=1.5,
    )
    assert manager._timeout == 1.5
    with patch.object(manager._session, "request") as mock_request:
        mock_request.return_value = make_response(200)
        manager.get("test_endpoint")
        assert mock_request.call_args.kwargs["timeout"] == 1.5


def test_timeout_exception_is_raised(manager):
    with (
        patch.object(
            manager._session,
            "request",
            side_effect=requests.exceptions.Timeout("read timed out"),
        ),
        pytest.raises(OuraTimeoutException, match="timed out after") as exc_info,
    ):
        manager.get("test_endpoint")
    assert isinstance(exc_info.value, OuraRequestException)
    assert isinstance(exc_info.value, OuraPyException)
    assert exc_info.value.url is not None
    assert "test_endpoint" in exc_info.value.url


def test_429_is_retried_then_succeeds(manager):
    with (
        patch.object(
            manager._session,
            "request",
            side_effect=[
                make_response(
                    429, reason="Too Many Requests", headers={"Retry-After": "1"}
                ),
                make_response(200),
            ],
        ) as mock_request,
        patch("oura_py.client.request_manager.time.sleep") as mock_sleep,
    ):
        result = manager.get("test_endpoint")
    assert result.status_code == 200
    assert mock_request.call_count == 2
    mock_sleep.assert_called_once_with(1.0)


def test_429_exhaustion_raises_rate_limit_exception(manager):
    with (
        patch.object(
            manager._session,
            "request",
            return_value=make_response(
                429,
                reason="Too Many Requests",
                headers={"Retry-After": "7"},
                json_data={"detail": "rate limited"},
            ),
        ) as mock_request,
        patch("oura_py.client.request_manager.time.sleep"),
        pytest.raises(OuraRateLimitException) as exc_info,
    ):
        manager.get("test_endpoint")

    error = exc_info.value
    assert isinstance(error, OuraResponseException)
    assert error.status_code == 429
    assert error.retry_after == 7.0
    assert error.detail == "rate limited"
    assert error.url is not None
    assert error.url.endswith("/test_endpoint")
    # initial attempt + max_retries additional attempts
    assert mock_request.call_count == manager._max_retries + 1


def test_backoff_is_exponential_without_server_hint(manager):
    with (
        patch.object(
            manager._session,
            "request",
            return_value=make_response(429, reason="Too Many Requests"),
        ),
        patch("oura_py.client.request_manager.time.sleep") as mock_sleep,
        pytest.raises(OuraRateLimitException),
    ):
        manager.get("test_endpoint")
    assert [call.args[0] for call in mock_sleep.call_args_list] == [0.5, 1.0]


def test_x_rate_limit_reset_header_is_used(manager):
    response = make_response(429, reason="Too Many Requests")
    response.headers = {"X-RateLimit-Reset": "0"}  # already in the past
    with (
        patch.object(manager._session, "request", return_value=response),
        patch("oura_py.client.request_manager.time.sleep") as mock_sleep,
        pytest.raises(OuraRateLimitException),
    ):
        manager.get("test_endpoint")
    assert all(call.args[0] == 0.0 for call in mock_sleep.call_args_list)


def test_gateway_error_retried_for_get(manager):
    with (
        patch.object(
            manager._session,
            "request",
            side_effect=[
                make_response(503, reason="Service Unavailable"),
                make_response(200),
            ],
        ) as mock_request,
        patch("oura_py.client.request_manager.time.sleep"),
    ):
        result = manager.get("test_endpoint")
    assert result.status_code == 200
    assert mock_request.call_count == 2


def test_gateway_error_not_retried_for_post(manager):
    with (
        patch.object(
            manager._session,
            "request",
            return_value=make_response(502, reason="Bad Gateway"),
        ) as mock_request,
        patch("oura_py.client.request_manager.time.sleep") as mock_sleep,
        pytest.raises(OuraServerException),
    ):
        manager.post("test_endpoint", data={"key": "value"})
    assert mock_request.call_count == 1
    mock_sleep.assert_not_called()


def test_500_is_not_retried(manager):
    with (
        patch.object(
            manager._session,
            "request",
            return_value=make_response(500, reason="Internal Server Error"),
        ) as mock_request,
        patch("oura_py.client.request_manager.time.sleep") as mock_sleep,
        pytest.raises(OuraServerException) as exc_info,
    ):
        manager.get("test_endpoint")
    assert mock_request.call_count == 1
    mock_sleep.assert_not_called()
    assert exc_info.value.status_code == 500


def test_401_maps_to_authentication_exception(manager):
    with (
        patch.object(
            manager._session,
            "request",
            return_value=make_response(
                401,
                reason="Unauthorized",
                json_data={"detail": "token expired"},
            ),
        ),
        pytest.raises(OuraAuthenticationException) as exc_info,
    ):
        manager.get("test_endpoint")
    error = exc_info.value
    assert error.status_code == 401
    assert error.detail == "token expired"
    assert str(error).startswith("401: Unauthorized")


def test_404_maps_to_not_found_exception(manager):
    with (
        patch.object(
            manager._session,
            "request",
            return_value=make_response(404, reason="Not Found"),
        ),
        pytest.raises(OuraNotFoundException) as exc_info,
    ):
        manager.get("missing_endpoint")
    assert exc_info.value.status_code == 404


def test_client_forwards_timeout_and_retry_options():
    client = OuraClient(
        client_id="client_id",
        token={"access_token": "test_token"},
        timeout=2.5,
        max_retries=1,
    )
    assert client._manager._timeout == 2.5
    assert client._manager._max_retries == 1


def test_client_defaults_match_constants():
    client = OuraClient(client_id="client_id", token={"access_token": "test_token"})
    assert client._manager._timeout == 30.0
    assert client._manager._max_retries == MAX_RETRIES
