"""OAuth 2.0 authentication for the Gmail API."""
from __future__ import annotations

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from .config import SCOPES, Settings


def get_credentials(settings: Settings) -> Credentials:
    """Return valid credentials, opening the browser for consent on first use."""
    creds: Credentials | None = None
    if settings.token_file.exists():
        creds = Credentials.from_authorized_user_file(str(settings.token_file), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        if not settings.credentials_file.exists():
            raise FileNotFoundError(
                f"{settings.credentials_file} not found. Download it from Google Cloud "
                "(APIs & Services > Credentials > OAuth client ID, type Desktop app)."
            )
        flow = InstalledAppFlow.from_client_secrets_file(str(settings.credentials_file), SCOPES)
        creds = flow.run_local_server(port=0)

    settings.token_file.write_text(creds.to_json(), encoding="utf-8")
    return creds


def build_gmail_service(settings: Settings):
    """Build an authenticated Gmail API client."""
    return build("gmail", "v1", credentials=get_credentials(settings), cache_discovery=False)
