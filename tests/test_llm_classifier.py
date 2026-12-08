"""LLM classifier tests with a fake DeepSeek client: no network, no API key needed."""
import json
from pathlib import Path
from types import SimpleNamespace

import httpx2 as httpx
import openai
import pytest

from email_classifier import pipeline
from email_classifier.llm_classifier import LLMClassifier, build_client, format_email
from email_classifier.models import Email, Importance
from email_classifier.report import build_report
from email_classifier.sources import SampleEmailSource

SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "unread_emails.json"


def make_email(**overrides) -> Email:
    data = dict(id="1", thread_id="t1", sender="Jane <jane@example.com>",
                subject="Contract review", date="", snippet="Can you review it?",
                body="Hi, can you review the contract by Thursday?")
    data.update(overrides)
    return Email(**data)


def response(payload=None, finish_reason="stop", text=None):
    text = text if text is not None else json.dumps(payload)
    message = SimpleNamespace(content=text)
    return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason=finish_reason)])


def status_error(cls, status):
    request = httpx.Request("POST", "https://api.deepseek.com/chat/completions")
    return cls("error", response=httpx.Response(status, request=request), body=None)


class FakeClient:
    """Mimics client.chat.completions.create and records each request."""

    def __init__(self, result):
        self.result = result
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


IMPORTANT = {
    "importance": "Important",
    "reason": "Client asks for a contract review this week.",
    "key_points": ["Review the contract", "Due Thursday"],
    "draft_reply": "Hi Jane,\nI'll review it and get back to you by Thursday.",
}


def test_llm_result_is_mapped_to_classification():
    result = LLMClassifier(FakeClient(response(IMPORTANT))).classify(make_email())

    assert result.importance is Importance.IMPORTANT
    assert result.key_points == ["Review the contract", "Due Thursday"]
    assert result.draft_reply.startswith("Hi Jane")


def test_request_uses_json_mode_without_thinking_by_default():
    client = FakeClient(response(IMPORTANT))
    LLMClassifier(client, model="deepseek-flash").classify(make_email())

    call = client.calls[0]
    assert call["model"] == "deepseek-flash"
    assert call["response_format"] == {"type": "json_object"}
    assert call["extra_body"] == {"thinking": {"type": "disabled"}}
    assert "reasoning_effort" not in call
    assert "json" in call["messages"][0]["content"].lower()  # required by DeepSeek JSON mode
    assert "<email>" in call["messages"][1]["content"]


def test_thinking_mode_sets_reasoning_effort():
    client = FakeClient(response(IMPORTANT))
    LLMClassifier(client, effort="high").classify(make_email())

    call = client.calls[0]
    assert call["reasoning_effort"] == "high"
    assert call["extra_body"] == {"thinking": {"type": "enabled"}}


def test_empty_draft_reply_becomes_none():
    payload = dict(IMPORTANT, importance="Low", key_points=[], draft_reply="  ")
    result = LLMClassifier(FakeClient(response(payload))).classify(make_email())
    assert result.importance is Importance.LOW
    assert result.draft_reply is None


@pytest.mark.parametrize("bad", [
    response(text="   "),                                        # JSON mode blank output
    response(text="not json"),
    response(dict(IMPORTANT, importance="Critical")),            # not a valid level
    response(dict(IMPORTANT, key_points="one point")),           # wrong type
    response(IMPORTANT, finish_reason="length"),                 # cut off
])
def test_unusable_output_falls_back_to_rules(bad):
    result = LLMClassifier(FakeClient(bad)).classify(make_email(subject="URGENT: sign today"))
    assert result.importance is Importance.URGENT
    assert "LLM output invalid" in result.reason


def test_server_error_falls_back_to_rules():
    error = status_error(openai.InternalServerError, 503)
    result = LLMClassifier(FakeClient(error)).classify(make_email())
    assert "LLM unavailable" in result.reason


def test_connection_error_falls_back_to_rules():
    error = openai.APIConnectionError(request=httpx.Request("POST", "https://api.deepseek.com"))
    result = LLMClassifier(FakeClient(error)).classify(make_email())
    assert "LLM unavailable" in result.reason


@pytest.mark.parametrize("cls,status", [
    (openai.AuthenticationError, 401),
    (openai.APIStatusError, 402),  # DeepSeek: insufficient balance
])
def test_fatal_errors_stop_the_run(cls, status):
    with pytest.raises(cls):
        LLMClassifier(FakeClient(status_error(cls, status))).classify(make_email())


def test_missing_api_key_is_reported():
    with pytest.raises(RuntimeError, match="DEEPSEEK_API_KEY"):
        build_client(None)


def test_email_body_falls_back_to_snippet():
    assert "Can you review it?" in format_email(make_email(body=""))


def test_pipeline_with_llm_classifier_writes_key_points_and_drafts(tmp_path):
    source = SampleEmailSource(SAMPLE)
    classifier = LLMClassifier(FakeClient(response(IMPORTANT)))
    results, report_path = pipeline.run(source, query="", max_emails=50,
                                        reports_dir=tmp_path, classify_fn=classifier)

    assert all(r.importance is Importance.IMPORTANT for r in results)
    assert set(source.applied_labels.values()) == {"Important"}
    report = report_path.read_text(encoding="utf-8")
    assert "Key points:" in report and "> I'll review it" in report


def test_report_renders_multiline_draft_as_quote():
    result = LLMClassifier(FakeClient(response(IMPORTANT))).classify(make_email())
    report = build_report([result])
    assert "    > Hi Jane," in report
    assert "    > I'll review it and get back to you by Thursday." in report
