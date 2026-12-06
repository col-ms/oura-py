"""Response wrappers returned by :class:`~oura_py.client.oura_client.OuraClient`."""

from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel


@dataclass
class Result:
    """Minimal response envelope returned by the HTTP request manager."""

    status_code: int
    data: Any


class OuraResponse[T: BaseModel]:
    """A decoded API response paired with its validation model.

    The raw payload is kept untouched so it can be inspected directly,
    while :meth:`model` lazily validates the payload into Pydantic models
    on first access and caches the result.
    """

    def __init__(
        self,
        data: Any,
        model_type: type[T] | None = None,
        metadata: dict[str, Any] | None = None,
    ):
        """Wrap a decoded payload.

        Args:
            data: Decoded JSON payload (dict or list of dicts).
            model_type: Pydantic model each record validates against.
            metadata: Free-form context (endpoint, parameters, ...) about
                how the payload was fetched.
        """
        self._data = data
        self._model_type = model_type
        self._metadata = metadata or {}

        self._model_cache: T | list[T] | None = None

    def raw(self) -> Any:
        """Return the decoded JSON payload exactly as received."""
        return self._data

    def model(self) -> T | list[T]:
        """Validate the payload into Pydantic model instance(s).

        Returns a single model for object payloads and a list for array
        payloads. Raises ``pydantic.ValidationError`` when a record does
        not match the model.

        Raises:
            TypeError: If no model type was provided for this response.
        """
        if self._model_type is None:
            raise TypeError("No data model defined for this response")

        if self._model_cache is not None:
            return self._model_cache

        if isinstance(self._data, list):
            self._model_cache = [
                self._model_type.model_validate(item) for item in self._data
            ]
        else:
            self._model_cache = self._model_type.model_validate(self._data)

        return self._model_cache

    def to_polars(self) -> Any:
        """Convert the validated records into a Polars DataFrame.

        Raises:
            NotImplementedError: Conversion is planned for a future release.
        """
        raise NotImplementedError("Polars conversion planned for a future release")

    def to_pandas(self) -> Any:
        """Convert the validated records into a Pandas DataFrame.

        Raises:
            NotImplementedError: Conversion is planned for a future release.
        """
        raise NotImplementedError("Pandas conversion planned for a future release")

    @property
    def metadata(self) -> dict[str, Any]:
        """Context recorded when the payload was fetched."""
        return self._metadata
