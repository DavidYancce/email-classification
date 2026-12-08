"""Orchestrates fetch -> classify -> label -> report."""
from __future__ import annotations

import logging
from pathlib import Path

from .classifier import classify
from .models import Classification
from .report import build_report, save_report
from .sources import EmailSource

logger = logging.getLogger(__name__)


def run(
    source: EmailSource,
    query: str,
    max_emails: int,
    reports_dir: Path,
    apply_labels: bool = True,
) -> tuple[list[Classification], Path]:
    emails = source.list_unread(query, max_emails)
    logger.info("Unread emails found: %d", len(emails))

    results = [classify(email) for email in emails]
    for result in results:
        logger.info("[%-9s] %s (%s)", result.importance.value,
                    result.email.subject[:70], result.email.sender)
        if apply_labels:
            source.apply_label(result.email.id, result.importance.value)

    report_path = save_report(build_report(results), reports_dir)
    logger.info("Summary saved to %s", report_path)
    return results, report_path
