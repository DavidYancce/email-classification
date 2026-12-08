"""Daily morning summary rendered as Markdown."""
from __future__ import annotations

from datetime import date
from pathlib import Path

from .models import Classification, Importance

SECTION_ORDER = (Importance.URGENT, Importance.IMPORTANT, Importance.NORMAL, Importance.LOW)


def build_report(results: list[Classification], today: date | None = None) -> str:
    today = today or date.today()
    lines = [
        f"# Email summary - {today.isoformat()}",
        "",
        f"Unread emails reviewed: {len(results)}",
        "",
    ]
    for level in SECTION_ORDER:
        group = [r for r in results if r.importance is level]
        if not group:
            continue
        lines += [f"## {level.value} ({len(group)})", ""]
        for result in group:
            lines.append(f"- **{result.email.subject}** - {result.email.sender}")
            lines.append(f"  - {result.email.snippet}")
            lines.append(f"  - Why: {result.reason}")
            lines.extend(f"  - {point}" for point in result.key_points)
            if result.draft_reply:
                lines.append(f"  - Draft reply: {result.draft_reply}")
        lines.append("")
    return "\n".join(lines)


def save_report(content: str, folder: Path, today: date | None = None) -> Path:
    today = today or date.today()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"summary-{today.isoformat()}.md"
    path.write_text(content, encoding="utf-8")
    return path
