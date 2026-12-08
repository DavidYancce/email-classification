"""Rule-based importance classification.

Used offline (`--classifier rules`) and as the fallback when the LLM classifier
(llm_classifier.py) cannot classify an email.
"""
from __future__ import annotations

import re

from .models import Classification, Email, Importance

URGENT_KEYWORDS = ("urgent", "asap", "today", "deadline", "overdue", "immediately")
# Whole words only, matched against the subject: body text such as "today's call"
# produced false positives when the snippet was included.
URGENT_PATTERN = re.compile(r"\b(" + "|".join(URGENT_KEYWORDS) + r")\b", re.IGNORECASE)
LOW_PRIORITY_SENDERS = ("no-reply", "noreply", "newsletter", "notifications", "marketing")
GMAIL_IMPORTANT_LABEL = "IMPORTANT"


def classify(email: Email) -> Classification:
    sender = email.sender.lower()

    if URGENT_PATTERN.search(email.subject):
        return Classification(email, Importance.URGENT, "Urgency keyword in subject")
    if any(marker in sender for marker in LOW_PRIORITY_SENDERS):
        return Classification(email, Importance.LOW, "Automated or promotional sender")
    if GMAIL_IMPORTANT_LABEL in email.label_ids:
        return Classification(email, Importance.IMPORTANT, "Marked important by Gmail")
    return Classification(email, Importance.NORMAL, "No special signals")
