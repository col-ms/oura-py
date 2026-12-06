from unittest.mock import Mock, patch

import pytest
import requests

from oura_py.client.request_manager import RequestManager
from oura_py.constants import WEBHOOK_URL
from oura_py.data.exceptions import OuraPyException


@pytest.fixture
def manager():
    return RequestManager(client_id="client_id", token={"access_token": "test_token"})


def test_good_manager_init(manager):
    assert manager._url == "https://api.ouraring.com/v2/usercollection"
    assert manager._session.token["access_token"] == "test_token"
    assert manager._session.token["token_type"] == "Bearer"
    assert manager._ssl_verify is True
    assert manager._logger.name == "oura_py.client.request_manager"


def test_init_ssl_verify_false():
    manager = RequestManager(
        client_id="client_id",
        token={"access_token": "test_token"},
        ssl_verify=False,
    )
    assert manager._ssl_verify is False


def test_bad_manage_init():
    with pytest.raises(TypeError):
        RequestManager()  # ty: ignore


def test_good_get(manager):
    with patch.object(manager._session, "request") as mock_request:
        mock_response = Mock(status_code=200, reason="OK")
        mock_response.json.return_value = {"data": "test data"}
        mock_request.return_value = mock_response

        result = manager.get("test_endpoint")
        assert result.data == {"data": "test data"}
        assert result.status_code == 200


def test_get_request_exception(manager):
    with (
        patch.object(
            manager._session,
            "request",
            side_effect=requests.exceptions.RequestException,
        ),
        pytest.raises(OuraPyException, match="Error making request"),
    ):
        manager.get("test_endpoint")


def test_get_bad_json(manager):
    with patch.object(manager._session, "request") as mock_request:
        mock_response = Mock()
        mock_response.json.side_effect = ValueError("No JSON object")
        mock_request.return_value = mock_response

        with pytest.raises(OuraPyException, match="Bad JSON in response"):
            manager.get("test_endpoint")


def test_get_non_2xx_status(manager):
    with patch.object(manager._session, "request") as mock_request:
        mock_response = Mock(status_code=404, reason="Not Found", ok=False)
        mock_response.json.return_value = {"error": "not found"}
        mock_request.return_value = mock_response

        with pytest.raises(OuraPyException, match="404: Not Found"):
            manager.get("test_endpoint")


def test_good_post(manager):
    with patch.object(manager._session, "request") as mock_request:
        mock_response = Mock(status_code=200, reason="OK")
        mock_response.json.return_value = {"data": "test data"}
        mock_request.return_value = mock_response

        result = manager.post("test_endpoint", data={"key": "value"})
        assert result.data == {"data": "test data"}


def test_list_response_is_wrapped_for_result_model(manager):
    with patch.object(manager._session, "request") as mock_request:
        mock_response = Mock(status_code=200, reason="OK")
        mock_response.json.return_value = [{"id": "subscription-1"}]
        mock_request.return_value = mock_response

        result = manager.get("test_endpoint")
        assert result.data == {"data": [{"id": "subscription-1"}]}


def test_relative_endpoint_joins_usercollection_base(manager):
    with patch.object(manager._session, "request") as mock_request:
        mock_response = Mock(status_code=200, reason="OK")
        mock_response.json.return_value = {"data": []}
        mock_request.return_value = mock_response

        manager.get("daily_activity")
        assert (
            mock_request.call_args.kwargs["url"]
            == "https://api.ouraring.com/v2/usercollection/daily_activity"
        )


def test_absolute_endpoint_passes_through_unchanged(manager):
    with patch.object(manager._session, "request") as mock_request:
        mock_response = Mock(status_code=200, reason="OK")
        mock_response.json.return_value = {"data": []}
        mock_request.return_value = mock_response

        manager.get(WEBHOOK_URL)
        assert mock_request.call_args.kwargs["url"] == WEBHOOK_URL
