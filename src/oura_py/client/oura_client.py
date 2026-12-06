"""Authenticated client for Oura's v2 API."""

from __future__ import annotations

import datetime as dt
from datetime import timedelta
from typing import Any, TypedDict, Unpack

from oura_py.auth.types import OAuthToken, TokenUpdater
from oura_py.client.request_manager import RequestManager
from oura_py.constants import (
    DEFAULT_TIMEOUT,
    DOC_ID_ERR_MSG,
    MAX_RETRIES,
    WEBHOOK_DATA_TYPES,
    WEBHOOK_URL,
    WebhookDataType,
)
from oura_py.data import models
from oura_py.data.response import OuraResponse


class DateRangeParams(TypedDict, total=False):
    """Optional query parameters for date-based Oura endpoints.

    All keys are optional; when dates are omitted the client defaults to
    a two-day window ending today (UTC).
    """

    start_date: str
    """Inclusive start date in ``YYYY-MM-DD`` format."""
    end_date: str
    """Inclusive end date in ``YYYY-MM-DD`` format."""
    end_day: str
    """Restrict results to records whose sleep end day matches."""
    next_token: str
    """Pagination token; cannot be combined with ``document_id``."""
    document_id: str
    """Fetch a single record by its Oura ID."""
    fields: str
    """Comma-separated list of fields to return."""


class DateTimeRangeParams(TypedDict, total=False):
    """Optional query parameters for datetime-based Oura endpoints.

    Used by high-resolution endpoints (``heartrate``, ``ring_battery_level``).
    Datetimes may be passed as ISO 8601 strings or ``datetime`` objects,
    which the client formats in UTC. When omitted, a two-day window ending
    now (UTC) is used.
    """

    start_datetime: str | dt.datetime
    """Inclusive start datetime."""
    end_datetime: str | dt.datetime
    """Inclusive end datetime."""
    latest: bool
    """Return only the most recent measurement window."""
    next_token: str
    """Pagination token; cannot be combined with ``document_id``."""
    document_id: str
    """Fetch a single record by its Oura ID."""
    fields: str
    """Comma-separated list of fields to return."""


class OuraClient:
    """Authenticated client for Oura's v2 API.

    The consuming application owns OAuth authorization and token persistence.
    Supply a complete OAuth token; ``token_updater`` is called by the request
    layer when a refreshed token is obtained.

    Requests time out after ``timeout`` seconds. Rate-limited (429) and
    transient gateway (502/503/504) responses are retried up to
    ``max_retries`` times with exponential backoff, honoring the server's
    ``Retry-After`` guidance when present.
    """

    def __init__(
        self,
        client_id: str,
        token: OAuthToken,
        client_secret: str | None = None,
        token_updater: TokenUpdater | None = None,
        ssl_verify: bool = True,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = MAX_RETRIES,
    ):
        """Initialize an authenticated Oura API client.

        Args:
            client_id: OAuth2 client ID of the Oura application.
            token: Complete OAuth token; ``access_token`` is required.
            client_secret: Application secret. Required for webhook
                operations.
            token_updater: Called with the refreshed token whenever the
                request layer obtains a new one; use it to persist the new
                credentials.
            ssl_verify: Set to ``False`` only to disable TLS certificate
                verification in exceptional circumstances.
            timeout: Per-request timeout in seconds (connect and read).
            max_retries: Additional attempts after a retryable failure.
        """

        if token is None:
            raise ValueError("token is required")

        self._manager = RequestManager(
            client_id=client_id,
            client_secret=client_secret,
            token=token,
            token_updater=token_updater,
            ssl_verify=ssl_verify,
            timeout=timeout,
            max_retries=max_retries,
        )
        self._client_id = client_id
        self._client_secret = client_secret

    def daily_activity(
        self, **kwargs: Unpack[DateRangeParams]
    ) -> OuraResponse[models.DailyActivity]:
        """Fetch daily activity summaries (steps, calories, MET, intensity).

        Keyword arguments: any subset of :class:`DateRangeParams`.
        """
        data, metadata = self._fetch("daily_activity", **kwargs)
        return OuraResponse(
            data=data, model_type=models.DailyActivity, metadata=metadata
        )

    def daily_cardiovascular_age(
        self, **kwargs: Unpack[DateRangeParams]
    ) -> OuraResponse[models.DailyCardiovascularAge]:
        """Fetch daily cardiovascular age measurements.

        Keyword arguments: any subset of :class:`DateRangeParams`.
        """
        data, metadata = self._fetch("daily_cardiovascular_age", **kwargs)
        return OuraResponse(
            data=data, model_type=models.DailyCardiovascularAge, metadata=metadata
        )

    def daily_readiness(
        self, **kwargs: Unpack[DateRangeParams]
    ) -> OuraResponse[models.DailyReadiness]:
        """Fetch daily readiness scores and their contributors.

        Keyword arguments: any subset of :class:`DateRangeParams`.
        """
        data, metadata = self._fetch("daily_readiness", **kwargs)
        return OuraResponse(
            data=data, model_type=models.DailyReadiness, metadata=metadata
        )

    def daily_resilience(
        self, **kwargs: Unpack[DateRangeParams]
    ) -> OuraResponse[models.DailyResilience]:
        """Fetch daily resilience levels.

        Keyword arguments: any subset of :class:`DateRangeParams`.
        """
        data, metadata = self._fetch("daily_resilience", **kwargs)
        return OuraResponse(
            data=data, model_type=models.DailyResilience, metadata=metadata
        )

    def daily_sleep(
        self, **kwargs: Unpack[DateRangeParams]
    ) -> OuraResponse[models.DailySleep]:
        """Fetch daily sleep scores and contributors.

        Keyword arguments: any subset of :class:`DateRangeParams`.
        """
        data, metadata = self._fetch("daily_sleep", **kwargs)
        return OuraResponse(data=data, model_type=models.DailySleep, metadata=metadata)

    def daily_spo2(
        self, **kwargs: Unpack[DateRangeParams]
    ) -> OuraResponse[models.DailySpo2]:
        """Fetch daily blood oxygen (SpO2) summaries.

        Keyword arguments: any subset of :class:`DateRangeParams`.
        """
        data, metadata = self._fetch("daily_spo2", **kwargs)
        return OuraResponse(data=data, model_type=models.DailySpo2, metadata=metadata)

    def daily_stress(
        self, **kwargs: Unpack[DateRangeParams]
    ) -> OuraResponse[models.DailyStress]:
        """Fetch daily stress summaries.

        Keyword arguments: any subset of :class:`DateRangeParams`.
        """
        data, metadata = self._fetch("daily_stress", **kwargs)
        return OuraResponse(data=data, model_type=models.DailyStress, metadata=metadata)

    def enhanced_tag(
        self, **kwargs: Unpack[DateRangeParams]
    ) -> OuraResponse[models.EnhancedTag]:
        """Fetch enhanced tags (user annotations).

        Keyword arguments: any subset of :class:`DateRangeParams`.
        """
        data, metadata = self._fetch("enhanced_tag", **kwargs)
        return OuraResponse(data=data, model_type=models.EnhancedTag, metadata=metadata)

    def heartrate(
        self, **kwargs: Unpack[DateTimeRangeParams]
    ) -> OuraResponse[models.Heartrate]:
        """Fetch high-resolution heart rate samples.

        Keyword arguments: any subset of :class:`DateTimeRangeParams`.
        """
        data, metadata = self._fetch("heartrate", **kwargs)
        return OuraResponse(data=data, model_type=models.Heartrate, metadata=metadata)

    def personal_info(self, **kwargs: Any) -> OuraResponse[models.PersonalInfo]:
        """Fetch the user's profile (age, weight, height, email).

        Takes no arguments; any keyword arguments are passed through as
        query parameters and are not part of the public contract.
        """
        data, metadata = self._fetch_direct("personal_info", **kwargs)
        return OuraResponse(
            data=data, model_type=models.PersonalInfo, metadata=metadata
        )

    def rest_mode_periods(
        self, **kwargs: Unpack[DateRangeParams]
    ) -> OuraResponse[models.RestModePeriod]:
        """Fetch rest mode periods.

        Keyword arguments: any subset of :class:`DateRangeParams`.
        """
        data, metadata = self._fetch("rest_mode_period", **kwargs)
        return OuraResponse(
            data=data, model_type=models.RestModePeriod, metadata=metadata
        )

    def ring_configuration(
        self, **kwargs: Any
    ) -> OuraResponse[models.RingConfiguration]:
        """Fetch the user's ring configuration (color, size, hardware).

        Takes no arguments; any keyword arguments are passed through as
        query parameters and are not part of the public contract.
        """
        data, metadata = self._fetch("ring_configuration", **kwargs)
        return OuraResponse(
            data=data, model_type=models.RingConfiguration, metadata=metadata
        )

    def session(
        self, **kwargs: Unpack[DateRangeParams]
    ) -> OuraResponse[models.Session]:
        """Fetch meditation and other session records.

        Keyword arguments: any subset of :class:`DateRangeParams`.
        """
        data, metadata = self._fetch("session", **kwargs)
        return OuraResponse(data=data, model_type=models.Session, metadata=metadata)

    def sleep(self, **kwargs: Unpack[DateRangeParams]) -> OuraResponse[models.Sleep]:
        """Fetch per-night sleep records with sleep-stage durations.

        Keyword arguments: any subset of :class:`DateRangeParams`.
        """
        data, metadata = self._fetch("sleep", **kwargs)
        return OuraResponse(data=data, model_type=models.Sleep, metadata=metadata)

    def sleep_time(
        self, **kwargs: Unpack[DateRangeParams]
    ) -> OuraResponse[models.SleepTime]:
        """Fetch sleep time recommendations and optimal bedtimes.

        Keyword arguments: any subset of :class:`DateRangeParams`.
        """
        data, metadata = self._fetch("sleep_time", **kwargs)
        return OuraResponse(data=data, model_type=models.SleepTime, metadata=metadata)

    def vo2_max(self, **kwargs: Unpack[DateRangeParams]) -> OuraResponse[models.VO2Max]:
        """Fetch VO2 max estimates.

        Keyword arguments: any subset of :class:`DateRangeParams`.
        """
        data, metadata = self._fetch("vo2_max", **kwargs)
        return OuraResponse(data=data, model_type=models.VO2Max, metadata=metadata)

    def workout(
        self, **kwargs: Unpack[DateRangeParams]
    ) -> OuraResponse[models.Workout]:
        """Fetch workout records.

        Keyword arguments: any subset of :class:`DateRangeParams`.
        """
        data, metadata = self._fetch("workout", **kwargs)
        return OuraResponse(data=data, model_type=models.Workout, metadata=metadata)

    def ring_battery_level(
        self, **kwargs: Unpack[DateTimeRangeParams]
    ) -> OuraResponse[models.RingBatteryLevel]:
        """Fetch ring battery level samples.

        Keyword arguments: any subset of :class:`DateTimeRangeParams`.
        """
        data, metadata = self._fetch("ring_battery_level", **kwargs)
        return OuraResponse(
            data=data, model_type=models.RingBatteryLevel, metadata=metadata
        )

    def list_webhook_subscriptions(
        self,
    ) -> OuraResponse[models.WebhookSubscription]:
        """List the application's webhook subscriptions."""
        result = self._manager.get(
            endpoint=WEBHOOK_URL, headers=self._webhook_headers()
        )
        return OuraResponse(
            data=result.data.get("data", []),
            model_type=models.WebhookSubscription,
            metadata={"endpoint": WEBHOOK_URL},
        )

    def get_webhook_subscription(
        self, subscription_id: str
    ) -> OuraResponse[models.WebhookSubscription]:
        """Get one webhook subscription by ID.

        Args:
            subscription_id: The ID of the subscription to fetch.
        """
        result = self._manager.get(
            f"{WEBHOOK_URL}/{subscription_id}", headers=self._webhook_headers()
        )
        return OuraResponse(
            data=result.data,
            model_type=models.WebhookSubscription,
            metadata={"endpoint": f"{WEBHOOK_URL}/{subscription_id}"},
        )

    def create_webhook_subscription(
        self, data: dict[str, str | WebhookDataType]
    ) -> OuraResponse[models.WebhookSubscription]:
        """Create a webhook subscription.

        Args:
            data: Request payload; must include ``callback_url`` and
                ``data_type``. ``data_type`` may be a
                :class:`~oura_py.constants.WebhookDataType` member or its
                string value.

        Raises:
            ValueError: If ``data_type`` is missing or not a recognized
                webhook data type.
        """
        payload = dict(data)
        data_type = payload.get("data_type")

        if isinstance(data_type, WebhookDataType):
            data_type = data_type.value
            payload["data_type"] = data_type
        if data_type not in WEBHOOK_DATA_TYPES:
            raise ValueError(f"Invalid webhook data type: {data_type!r}")
        result = self._manager.post(
            endpoint=WEBHOOK_URL, data=payload, headers=self._webhook_headers()
        )
        return OuraResponse(
            data=result.data,
            model_type=models.WebhookSubscription,
            metadata={"endpoint": WEBHOOK_URL, "data": payload},
        )

    def update_webhook_subscription(
        self, subscription_id: str, data: dict[str, str | WebhookDataType]
    ) -> OuraResponse[models.WebhookSubscription]:
        """Update an existing webhook subscription.

        Args:
            subscription_id: The ID of the subscription to update.
            data: Fields to change, e.g. ``callback_url``.
        """
        result = self._manager.put(
            f"{WEBHOOK_URL}/{subscription_id}",
            data=data,
            headers=self._webhook_headers(),
        )
        return OuraResponse(
            data=result.data,
            model_type=models.WebhookSubscription,
            metadata={"endpoint": f"{WEBHOOK_URL}/{subscription_id}", "data": data},
        )

    def renew_webhook_subscription(
        self, subscription_id: str
    ) -> OuraResponse[models.WebhookSubscription]:
        """Renew a webhook subscription's lease to keep it active.

        Args:
            subscription_id: The ID of the subscription to renew.
        """
        result = self._manager.put(
            endpoint=f"{WEBHOOK_URL}/renew/{subscription_id}",
            headers=self._webhook_headers(),
        )
        return OuraResponse(
            data=result.data,
            model_type=models.WebhookSubscription,
            metadata={"endpoint": f"{WEBHOOK_URL}/renew/{subscription_id}"},
        )

    def delete_webhook_subscription(self, subscription_id: str) -> None:
        """Delete a webhook subscription.

        Args:
            subscription_id: The ID of the subscription to delete.
        """
        self._manager.delete(
            endpoint=f"{WEBHOOK_URL}/{subscription_id}",
            headers=self._webhook_headers(),
        )

    def _fetch(
        self, endpoint: str, **kwargs: Any
    ) -> tuple[list[dict[str, Any]] | dict[str, Any], dict[str, Any]]:
        """Fetch all pages for an endpoint and flatten the records."""
        document_id = kwargs.pop("document_id", None)
        if document_id is not None:
            if kwargs.get("next_token") is not None:
                raise ValueError(DOC_ID_ERR_MSG)
            kwargs.pop("start_date", None)
            kwargs.pop("end_date", None)
            return self._fetch_direct(f"{endpoint}/{document_id}", **kwargs)

        kwargs = self._set_default_dates(endpoint, **kwargs)
        params = self._compact_params(**kwargs)
        request_params = params.copy()

        records: list[dict[str, Any]] = []
        next_token: str | None = None

        while True:
            if next_token is not None:
                params["next_token"] = next_token

            result = self._manager.get(endpoint, params=params)
            data = result.data
            records.extend(data.get("data", []))
            next_token = data.get("next_token")

            if next_token is None:
                break

        metadata = {
            "endpoint": endpoint,
            "params": request_params,
        }

        return records, metadata

    def _fetch_direct(
        self, endpoint: str, **kwargs: Any
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """Fetch a single payload without pagination."""
        params = self._compact_params(**kwargs)
        result = self._manager.get(endpoint, params=params)
        return result.data, {"endpoint": endpoint, "params": params}

    def _webhook_headers(self) -> dict[str, str]:
        """Build the authentication headers required by the webhook API."""
        if not self._client_secret:
            raise ValueError("client_secret is required for webhook operations")
        return {
            "x-client-id": self._client_id,
            "x-client-secret": self._client_secret,
        }

    @staticmethod
    def _set_default_dates(endpoint: str, **kwargs: Any) -> dict[str, Any]:
        """Apply two-day default date bounds when dates are omitted."""
        if endpoint in {"heartrate", "ring_battery_level"}:
            return OuraClient._set_default_datetimes(**kwargs)

        end_date = kwargs.get("end_date")
        start_date = kwargs.get("start_date")

        if end_date is None:
            end_date = dt.datetime.now(dt.UTC).date().isoformat()

        if start_date is None:
            start_date = (
                dt.date.fromisoformat(end_date) - timedelta(days=1)
            ).isoformat()

        kwargs["start_date"] = start_date
        kwargs["end_date"] = end_date

        return kwargs

    @staticmethod
    def _set_default_datetimes(**kwargs: Any) -> dict[str, Any]:
        """Apply two-day default datetime bounds when datetimes are omitted."""
        kwargs.pop("start_date", None)
        kwargs.pop("end_date", None)

        end_datetime = kwargs.get("end_datetime")
        if end_datetime is None:
            end_datetime = dt.datetime.now(dt.UTC)
        elif isinstance(end_datetime, str):
            end_datetime = dt.datetime.fromisoformat(end_datetime)

        start_datetime = kwargs.get("start_datetime")
        if start_datetime is None:
            start_datetime = end_datetime - timedelta(days=1)

        kwargs["start_datetime"] = OuraClient._format_datetime(start_datetime)
        kwargs["end_datetime"] = OuraClient._format_datetime(end_datetime)
        return kwargs

    @staticmethod
    def _format_datetime(value: dt.datetime | str) -> str:
        """Render a datetime as an ISO 8601 string in ``Z`` (UTC) form."""
        if isinstance(value, dt.datetime):
            return value.isoformat().replace("+00:00", "Z")
        return value

    @staticmethod
    def _compact_params(**params: Any) -> dict[str, Any]:
        """Remove unset optional query parameters before sending a request."""
        return {key: value for key, value in params.items() if value is not None}
