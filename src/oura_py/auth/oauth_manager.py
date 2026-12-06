"""OAuth2 helpers for obtaining and refreshing Oura API tokens."""

from collections.abc import Sequence

from requests_oauthlib import OAuth2Session

from oura_py.auth.types import OAuthToken
from oura_py.constants import AUTHORIZE_URL, TOKEN_URL


class OuraOAuth2Client:
    """Drives the Oura OAuth2 authorization-code flow.

    Wrap an application's client credentials to build authorization URLs,
    exchange authorization codes for tokens, and refresh access tokens.
    """

    def __init__(self, client_id: str, client_secret: str) -> None:
        """Initialize the OAuth2 client.

        Args:
            client_id: OAuth2 client ID of the Oura application.
            client_secret: OAuth2 client secret of the application.

        Raises:
            ValueError: If either credential is empty.
        """
        if not client_id or not client_secret:
            raise ValueError("client_id and client_secret are required")
        self.client_id = client_id
        self.client_secret = client_secret
        self.session = OAuth2Session(
            client_id=self.client_id,
            auto_refresh_url=TOKEN_URL,
            auto_refresh_kwargs={
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            },
        )

    def get_authorization_url(
        self,
        scope: Sequence[str] | None = None,
        redirect_uri: str | None = None,
        state: str | None = None,
    ) -> tuple[str, str]:
        """Build the URL the user should visit to authorize the application.

        Args:
            scope: OAuth scopes to request; defaults to the session's
                configured scope.
            redirect_uri: Where Oura should redirect after authorization.
            state: Anti-CSRF state value echoed back by Oura.

        Returns:
            A ``(authorization_url, state)`` tuple.
        """
        self.session.scope = scope
        self.session.redirect_uri = redirect_uri
        return self.session.authorization_url(url=AUTHORIZE_URL, state=state)

    def exchange_code(self, code: str) -> OAuthToken:
        """Exchange an authorization code for an OAuth token.

        Args:
            code: The authorization code returned to your redirect URI.

        Returns:
            The token dict, including access and refresh tokens.
        """
        return self.session.fetch_token(
            token_url=TOKEN_URL,
            code=code,
            client_secret=self.client_secret,
            include_client_id=True,
        )

    def refresh_access_token(self, refresh_token: str) -> OAuthToken:
        """Refresh an access token using a refresh token.

        Args:
            refresh_token: A valid Oura refresh token.

        Returns:
            The refreshed token dict; the original ``refresh_token`` is
            preserved when Oura does not return a new one.

        Raises:
            ValueError: If ``refresh_token`` is empty.
        """
        if not refresh_token:
            raise ValueError("refresh_token is required")
        token = self.session.refresh_token(
            token_url=TOKEN_URL,
            refresh_token=refresh_token,
            client_id=self.client_id,
            client_secret=self.client_secret,
        )
        token.setdefault("refresh_token", refresh_token)
        return token
