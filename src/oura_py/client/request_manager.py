"""Authenticated HTTP transport with timeouts, retries, and error mapping."""

import logging
import time
from typing import cast
from urllib.parse import urljoin

import requests
from requests_oauthlib import OAuth2Session

from oura_py.auth.types import OAuthToken, TokenUpdater
from oura_py.constants import (
    BASE_URL,
    DEFAULT_TIMEOUT,
    IDEMPOTENT_METHODS,
    MAX_RETRIES,
    PATH,
    RETRY_BACKOFF_BASE,
    RETRY_BACKOFF_CAP,
    RETRY_GATEWAY_STATUS_CODES,
    RETRY_STATUS_CODES,
    TOKEN_URL,
    VERSION,
)
from oura_py.data.exceptions import (
    OuraAuthenticationException,
    OuraNotFoundException,
    OuraRateLimitException,
    OuraRequestException,
    OuraResponseException,
    OuraServerException,
    OuraTimeoutException,
)
from oura_py.data.response import Result


class RequestManager:
    """Authenticated HTTP session with retries, backoff, and error mapping."""

    def __init__(
        self,
        client_id: str,
        token: OAuthToken,
        client_secret: str | None = None,
        token_updater: TokenUpdater | None = None,
        ssl_verify: bool = True,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = MAX_RETRIES,
    ) -> None:
        """Manage authenticated HTTP requests to the Oura API."""
        self._url = f"{BASE_URL}/{VERSION}/{PATH}"
        self._client_id = client_id
        self._client_secret = client_secret
        self._ssl_verify = ssl_verify
        self._timeout = timeout
        self._max_retries = max_retries
        self._logger = logging.getLogger(__name__)
        if not ssl_verify:
            import urllib3

            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

        token = cast(OAuthToken, dict(token))
        if not token.get("access_token"):
            raise ValueError("token must contain an access_token")
        token.setdefault("token_type", "Bearer")

        self._session = OAuth2Session(
            client_id=client_id,
            token=token,
            auto_refresh_url=TOKEN_URL,
            auto_refresh_kwargs={
                "client_id": client_id,
                "client_secret": client_secret,
            },
            token_updater=token_updater,
        )

    def get(
        self,
        endpoint: str,
        params: dict | None = None,
        headers: dict[str, str] | None = None,
    ) -> Result:
        """Send a GET request to the specified endpoint."""
        return self._request(
            method="GET", endpoint=endpoint, params=params, headers=headers
        )

    def post(
        self,
        endpoint: str,
        params: dict | None = None,
        data: dict | None = None,
        headers: dict[str, str] | None = None,
    ) -> Result:
        """Send a POST request to the specified endpoint."""
        return self._request(
            method="POST", endpoint=endpoint, params=params, data=data, headers=headers
        )

    def put(
        self,
        endpoint: str,
        data: dict | None = None,
        headers: dict[str, str] | None = None,
    ) -> Result:
        """Send a PUT request to the specified endpoint."""
        return self._request(
            method="PUT", endpoint=endpoint, data=data, headers=headers
        )

    def delete(self, endpoint: str, headers: dict[str, str] | None = None) -> Result:
        """Send a DELETE request to an API endpoint."""
        return self._request(method="DELETE", endpoint=endpoint, headers=headers)

    def _request(
        self,
        method: str,
        endpoint: str,
        params: dict | None = None,
        data: dict | None = None,
        headers: dict[str, str] | None = None,
    ) -> Result:
        """Send a request and return its decoded response.

        Requests time out after ``self._timeout`` seconds. Rate-limited
        (429) responses are retried with exponential backoff, and gateway
        errors (502/503/504) are retried for idempotent methods only.

        ``endpoint`` may be a bare path relative to the usercollection
        endpoint (e.g. ``"daily_activity"``) or an absolute URL, which is
        passed through unchanged so version-root endpoints such as webhooks
        need no special-casing here.
        """
        url = urljoin(f"{self._url}/", endpoint)
        attempts = self._max_retries + 1
        response: requests.Response | None = None

        for attempt in range(attempts):
            try:
                self._logger.debug("method=%s url=%s params=%s", method, url, params)
                response = self._session.request(
                    method=method,
                    url=url,
                    params=params,
                    json=data if method in {"POST", "PUT", "PATCH"} else None,
                    headers=headers,
                    verify=self._ssl_verify,
                    timeout=self._timeout,
                )
            except requests.exceptions.Timeout as e:
                self._logger.error(
                    "Timed out after %ss: method=%s url=%s", self._timeout, method, url
                )
                raise OuraTimeoutException(
                    f"Request to {url} timed out after {self._timeout}s",
                    url=url,
                ) from e
            except requests.exceptions.RequestException as e:
                self._logger.error(str(e))
                raise OuraRequestException("Error making request", url=url) from e

            if response is not None and self._should_retry(response, method, attempt):
                delay = self._retry_delay(response, attempt)
                self._logger.warning(
                    "method=%s url=%s returned %s; retrying in %.1fs "
                    "(attempt %d of %d)",
                    method,
                    url,
                    response.status_code,
                    delay,
                    attempt + 1,
                    self._max_retries,
                )
                time.sleep(delay)
                continue
            break

        if response is None:  # pragma: no cover - loop always assigns or raises
            raise OuraRequestException("Error making request", url=url)

        if response.status_code == 204 or not response.content:
            data_out = {}
        else:
            try:
                data_out = response.json()
            except ValueError as e:
                raise OuraResponseException(
                    "Bad JSON in response",
                    status_code=response.status_code,
                    url=url,
                ) from e
        # Result currently models payloads as dictionaries. Some Oura
        # endpoints, including webhook subscription listing, return a
        # top-level JSON array, so preserve that payload under ``data``.
        if not isinstance(data_out, dict):
            data_out = {"data": data_out}
        if response.ok:
            return Result(status_code=response.status_code, data=data_out)
        raise self._build_exception(response, url, data_out)

    def _build_exception(
        self, response: requests.Response, url: str, data_out: dict
    ) -> OuraResponseException:
        """Map a failed response onto the most specific exception type."""
        status_code = response.status_code
        detail = data_out.get("detail") if isinstance(data_out, dict) else None
        error_message = f"{status_code}: {response.reason}"
        if detail:
            error_message += f" - {detail}"
        elif data_out:
            error_message += f" - {data_out}"

        kwargs = {
            "status_code": status_code,
            "url": url,
            "detail": str(detail) if detail else None,
        }
        if status_code == 429:
            exception: OuraResponseException = OuraRateLimitException(
                error_message,
                retry_after=self._parse_server_delay(response),
                **kwargs,
            )
        elif status_code in (401, 403):
            exception = OuraAuthenticationException(error_message, **kwargs)
        elif status_code == 404:
            exception = OuraNotFoundException(error_message, **kwargs)
        elif status_code >= 500:
            exception = OuraServerException(error_message, **kwargs)
        else:
            exception = OuraResponseException(error_message, **kwargs)

        self._logger.error(error_message)
        return exception

    def _should_retry(
        self, response: requests.Response, method: str, attempt: int
    ) -> bool:
        """Whether another attempt is worthwhile for this response."""
        if attempt >= self._max_retries:
            return False
        if response.status_code in RETRY_STATUS_CODES:
            return True
        return response.status_code in RETRY_GATEWAY_STATUS_CODES and (
            method in IDEMPOTENT_METHODS
        )

    def _retry_delay(self, response: requests.Response, attempt: int) -> float:
        """Seconds to wait before the next attempt.

        Honors the server's ``Retry-After`` header (or the Oura-specific
        ``X-RateLimit-Reset`` epoch timestamp) when present, otherwise
        falls back to capped exponential backoff.
        """
        server_delay = self._parse_server_delay(response)
        if server_delay is not None:
            return server_delay
        return min(RETRY_BACKOFF_BASE * (2**attempt), RETRY_BACKOFF_CAP)

    def _parse_server_delay(self, response: requests.Response) -> float | None:
        headers = response.headers or {}
        retry_after = headers.get("Retry-After")
        if retry_after is not None:
            try:
                return max(float(retry_after), 0.0)
            except (TypeError, ValueError):
                pass
        reset = headers.get("X-RateLimit-Reset")
        if reset is not None:
            try:
                return max(float(reset) - time.time(), 0.0)
            except (TypeError, ValueError):
                pass
        return None
