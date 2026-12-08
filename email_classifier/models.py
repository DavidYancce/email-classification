"""Data structures shared across modules."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Importance(str, Enum):
    URGENT = "Urgent"
    IMPORTANT = "Important"
    NORMAL = "Normal"
    LOW = "Low"


@dataclass
class Email:
    id: str
    thread_id: str
    sender: str
    subject: str
    date: str
    snippet: str
    body: str = ""
    label_ids: list[str] = field(default_factory=list)


@dataclass
class Classification:
    email: Email
    importance: Importance
    reason: str = ""
    key_points: list[str] = field(default_factory=list)
    draft_reply: str | None = None
