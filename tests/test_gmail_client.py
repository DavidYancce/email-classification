import base64

from email_classifier.gmail_client import extract_plain_text


def encode(text: str) -> str:
    return base64.urlsafe_b64encode(text.encode()).decode()


def test_extracts_nested_plain_text():
    payload = {
        "mimeType": "multipart/mixed",
        "parts": [
            {"mimeType": "multipart/alternative", "parts": [
                {"mimeType": "text/html", "body": {"data": encode("<p>Hi</p>")}},
                {"mimeType": "text/plain", "body": {"data": encode("Hi there")}},
            ]},
        ],
    }
    assert extract_plain_text(payload) == "Hi there"


def test_returns_empty_when_no_plain_text():
    assert extract_plain_text({"mimeType": "text/html", "body": {"data": encode("<b>x</b>")}}) == ""
