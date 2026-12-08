from pathlib import Path

from email_classifier import pipeline
from email_classifier.models import Importance
from email_classifier.sources import SampleEmailSource

SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "unread_emails.json"


def test_pipeline_runs_on_sample_data(tmp_path):
    source = SampleEmailSource(SAMPLE)
    results, report_path = pipeline.run(source, query="", max_emails=50, reports_dir=tmp_path)

    assert len(results) == 6
    assert source.applied_labels["msg-001"] == Importance.URGENT.value
    assert source.applied_labels["msg-003"] == Importance.LOW.value
    report = report_path.read_text(encoding="utf-8")
    assert "## Urgent" in report and "Q4 budget" in report


def test_dry_run_applies_no_labels(tmp_path):
    source = SampleEmailSource(SAMPLE)
    pipeline.run(source, query="", max_emails=50, reports_dir=tmp_path, apply_labels=False)
    assert source.applied_labels == {}
