"""Gmail API access: read unread messages and manage labels."""
from __future__ import annotations

import base64

from .models import Email

LABEL_PREFIX = "AI"  # Labels are created as "AI/Urgent", "AI/Important", etc.


class GmailClient:
    """EmailSource implementation backed by the Gmail API."""

    def __init__(self, service):
        self.service = service
        self._label_cache: dict[str, str] | None = None

    # ---------- Reading ----------
    def list_unread(self, query: str, max_results: int) -> list[Email]:
        messages_api = self.service.users().messages()
        ids: list[str] = []
        request = messages_api.list(userId="me", q=query, maxResults=min(max_results, 500))
        while request is not None and len(ids) < max_results:
            response = request.execute()
            ids.extend(m["id"] for m in response.get("messages", []))
            request = messages_api.list_next(request, response)
        return [self.get_email(message_id) for message_id in ids[:max_results]]

    def get_email(self, message_id: str) -> Email:
        msg = (
            self.service.users().messages()
            .get(userId="me", id=message_id, format="full")
            .execute()
        )
        headers = {h["name"].lower(): h["value"] for h in msg["payload"].get("headers", [])}
        return Email(
            id=msg["id"],
            thread_id=msg["threadId"],
            sender=headers.get("from", ""),
            subject=headers.get("subject", "(no subject)"),
            date=headers.get("date", ""),
            snippet=msg.get("snippet", ""),
            body=extract_plain_text(msg["payload"]),
            label_ids=msg.get("labelIds", []),
        )

    # ---------- Labels ----------
    def _labels(self) -> dict[str, str]:
        if self._label_cache is None:
            response = self.service.users().labels().list(userId="me").execute()
            self._label_cache = {label["name"]: label["id"] for label in response.get("labels", [])}
        return self._label_cache

    def ensure_label(self, name: str) -> str:
        """Return the id of label AI/<name>, creating it if needed."""
        full_name = f"{LABEL_PREFIX}/{name}"
        labels = self._labels()
        if full_name not in labels:
            created = self.service.users().labels().create(
                userId="me",
                body={
                    "name": full_name,
                    "labelListVisibility": "labelShow",
                    "messageListVisibility": "show",
                },
            ).execute()
            labels[full_name] = created["id"]
        return labels[full_name]

    def apply_label(self, message_id: str, name: str) -> None:
        """Add the label without marking the message as read."""
        label_id = self.ensure_label(name)
        self.service.users().messages().modify(
            userId="me", id=message_id, body={"addLabelIds": [label_id]}
        ).execute()


def extract_plain_text(payload: dict) -> str:
    """Return the first text/plain part of a message, walking nested multipart payloads."""
    data = payload.get("body", {}).get("data")
    if payload.get("mimeType") == "text/plain" and data:
        return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
    for part in payload.get("parts") or []:
        text = extract_plain_text(part)
        if text:
            return text
    return ""
