"""Shared Google OAuth + service builder.

Uses an installed-app flow against credentials JSON (Desktop app type) and
caches the token at GOOGLE_TOKEN_PATH. Idempotent — safe to call from each
connector's constructor.
"""

from __future__ import annotations

import os
from pathlib import Path

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/drive.metadata.readonly",
    "https://www.googleapis.com/auth/calendar.readonly",
]


def get_credentials():
    """Returns a google.oauth2.credentials.Credentials instance, or None.

    Returns None (rather than raising) when no client secrets are configured —
    this lets the CLI fall back to the cache connector so the rest of the
    pipeline still works in test/demo mode.
    """
    secrets = os.environ.get("GOOGLE_CLIENT_SECRETS")
    token_path = Path(os.environ.get("GOOGLE_TOKEN_PATH", "./secrets/google_token.json"))

    if not secrets or not Path(secrets).exists():
        return None

    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(secrets, SCOPES)
            creds = flow.run_local_server(port=0)
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json())

    return creds


def build_service(api: str, version: str):
    creds = get_credentials()
    if creds is None:
        return None
    from googleapiclient.discovery import build
    return build(api, version, credentials=creds, cache_discovery=False)
