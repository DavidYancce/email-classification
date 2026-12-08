"""Email sources: the common interface plus an offline source backed by sample data."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol

from .models import Email


class EmailSource(Protocol):
    """Anything that can list unread emails and label them."""

    def list_unread(self, query: str, max_results: int) -> list[Email]: ...

    def apply_label(self, message_id: str, name: str) -> None: ...


class SampleEmailSource:
    """Reads emails from a JSON file so the pipeline can run without a Gmail account."""

    def __init__(self, path: Path):
        self.path = path
        self.applied_labels: dict[str, str] = {}

    def list_unread(self, query: str, max_results: int) -> list[Email]:
        records = json.loads(self.path.read_text(encoding="utf-8"))
        return [Email(**record) for record in records][:max_results]

    def apply_label(self, message_id: str, name: str) -> None:
        self.applied_labels[message_id] = name
