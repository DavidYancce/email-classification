"""Command-line entry point:
python -m email_classifier [--sample FILE] [--dry-run] [--classifier llm|rules]"""
from __future__ import annotations

import argparse
import logging
from pathlib import Path

from . import pipeline
from .classifier import classify
from .config import load_settings
from .sources import EmailSource, SampleEmailSource


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Classify unread Gmail emails by importance.")
    parser.add_argument("--sample", type=Path, metavar="FILE",
                        help="Read emails from a JSON sample file instead of Gmail.")
    parser.add_argument("--dry-run", action="store_true",
                        help="Classify and write the summary without applying Gmail labels.")
    parser.add_argument("--classifier", choices=("llm", "rules"),
                        help="llm: DeepSeek classifies, summarizes and drafts replies; "
                             "rules: offline keyword rules (default: CLASSIFIER in .env, else llm).")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(levelname)s %(message)s")
    settings = load_settings()

    source: EmailSource
    if args.sample:
        source = SampleEmailSource(args.sample)
    else:
        # Imported lazily so the offline sample mode works without Google credentials.
        from .auth import build_gmail_service
        from .gmail_client import GmailClient

        source = GmailClient(build_gmail_service(settings))

    classify_fn = classify
    if (args.classifier or settings.classifier) == "llm":
        from .llm_classifier import LLMClassifier, build_client

        classify_fn = LLMClassifier(build_client(settings.deepseek_api_key),
                                    model=settings.llm_model, effort=settings.llm_effort)

    pipeline.run(
        source,
        query=settings.query,
        max_emails=settings.max_emails,
        reports_dir=settings.reports_dir,
        apply_labels=not args.dry_run,
        classify_fn=classify_fn,
    )


if __name__ == "__main__":
    main()
