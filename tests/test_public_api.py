import oura_py
from oura_py import auth, client, data
from oura_py.auth.oauth_manager import OuraOAuth2Client
from oura_py.client.oura_client import OuraClient
from oura_py.data import exceptions as exceptions_module
from oura_py.data import models
from oura_py.data.response import OuraResponse


def test_top_level_public_exports():
    assert oura_py.__all__ == ["OuraClient", "WebhookDataType"]
    assert oura_py.OuraClient is OuraClient


def test_client_public_exports():
    assert client.__all__ == ["OuraClient"]
    assert client.OuraClient is OuraClient
    assert not hasattr(client, "RequestManager")


def test_data_public_exports():
    assert data.__all__ == [
        "OuraAuthenticationException",
        "OuraNotFoundException",
        "OuraPyException",
        "OuraRateLimitException",
        "OuraRequestException",
        "OuraResponse",
        "OuraResponseException",
        "OuraServerException",
        "OuraTimeoutException",
        "models",
    ]
    for name in data.__all__:
        if name in ("models", "OuraResponse"):
            continue
        assert getattr(data, name) is getattr(exceptions_module, name)
    assert data.OuraResponse is OuraResponse
    assert data.models is models


def test_auth_public_exports():
    assert auth.__all__ == ["OAuthToken", "OuraOAuth2Client", "TokenUpdater"]
    assert auth.OuraOAuth2Client is OuraOAuth2Client
