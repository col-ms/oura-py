from typing import Any

from pydantic import BaseModel


class OuraResponse[T: BaseModel]:
    def __init__(
        self,
        data: Any,
        model_type: type[T] | None = None,
        metadata: dict[str, Any] | None = None,
    ):
        self._data = data
        self._model_type = model_type
        self._metadata = metadata or {}

    def raw(self) -> Any:
        return self._data

    def model(self) -> T | list[T]:
        if self._model_type is None:
            raise TypeError("No data model defined for this response")

        if isinstance(self._data, list):
            return [self._model_type.model_validate(item) for item in self._data]
        return self._model_type.model_validate(self._data)

    @property
    def metadata(self) -> dict[str, Any]:
        return self._metadata
