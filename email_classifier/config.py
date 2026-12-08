"""Application settings loaded from environment variables (or a .env file)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# gmail.modify allows reading messages and adding/removing labels, but not permanent deletion.
SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]


@dataclass(frozen=True)
class Settings:
    credentials_file: Path
    token_file: Path
    max_emails: int
    query: str
    reports_dir: Path
    classifier: str
    llm_model: str
    llm_effort: str
    deepseek_api_key: str | None


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        credentials_file=Path(os.getenv("GMAIL_CREDENTIALS_FILE", "credentials.json")),
        token_file=Path(os.getenv("GMAIL_TOKEN_FILE", "token.json")),
        max_emails=int(os.getenv("MAX_EMAILS", "50")),
        query=os.getenv("GMAIL_QUERY", "is:unread in:inbox"),
        reports_dir=Path(os.getenv("REPORTS_DIR", "reports")),
        classifier=os.getenv("CLASSIFIER", "llm"),
        llm_model=os.getenv("DEEPSEEK_MODEL", "deepseek-flash"),
        llm_effort=os.getenv("LLM_EFFORT", "none"),
        deepseek_api_key=os.getenv("DEEPSEEK_API_KEY") or None,
    )
