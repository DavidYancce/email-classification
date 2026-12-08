# Email Classifier for Gmail

Reads your unread Gmail messages, classifies each one by importance, applies a
Gmail label (`AI/Urgent`, `AI/Important`, `AI/Normal`, `AI/Low`) and writes a
daily morning summary to `reports/summary-YYYY-MM-DD.md`.

> **Status: skeleton (v0.1).** Classification is rule-based for now. The next
> milestone replaces it with an LLM that also extracts key points and drafts
> replies.

## Key features

- Gmail API integration with OAuth 2.0 (`gmail.modify` scope; never deletes mail).
- Labels are added without marking messages as read.
- Offline mode with sample data, so anyone can try it without a Gmail account.
- Daily Markdown summary grouped by importance.
- `--dry-run` to preview results without touching Gmail.
- Unit tests with `pytest`.

## Architecture

```
            +-----------------+
            |  EmailSource    |  GmailClient (Gmail API) or SampleEmailSource (JSON)
            +--------+--------+
                     | list_unread()
                     v
            +-----------------+
            |  classifier     |  rules today, LLM next
            +--------+--------+
                     | Classification
          +----------+-----------+
          v                      v
  apply_label() (Gmail)   report.py -> reports/summary-YYYY-MM-DD.md
```

```
email_classifier/
  __main__.py      # CLI entry point
  pipeline.py      # fetch -> classify -> label -> report
  config.py        # settings from .env
  auth.py          # Gmail OAuth flow
  gmail_client.py  # Gmail API: read messages, manage labels
  sources.py       # EmailSource interface + offline sample source
  classifier.py    # importance classification
  report.py        # morning summary in Markdown
  models.py        # Email, Classification, Importance
samples/
  unread_emails.json  # dummy emails for offline testing
tests/                # pytest suite
```

## Setup

Requires Python 3.10+.

```powershell
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env           # macOS/Linux: cp .env.example .env
```

### Gmail access (only needed for real mail)

1. Go to https://console.cloud.google.com/ and create a project.
2. *APIs & Services > Library*: enable **Gmail API**.
3. *APIs & Services > OAuth consent screen*: choose **External** and add your
   address as a **test user**.
4. *APIs & Services > Credentials > Create credentials > OAuth client ID*,
   type **Desktop app**. Download the JSON and save it in the project root as
   `credentials.json`.

The first real run opens a browser for consent and stores the token in
`token.json`. `credentials.json`, `token.json` and `.env` are git-ignored.

## Usage

```powershell
# Try it immediately with the dummy data (no Google account needed)
python -m email_classifier --sample samples/unread_emails.json

# Real Gmail, preview only (no labels applied)
python -m email_classifier --dry-run

# Real Gmail, apply labels
python -m email_classifier

# Run the tests
python -m pytest
```

## Core prompts

_To be filled in as the LLM stage is built._ This section will list the main
prompts used during development (code generation, debugging) and the runtime
prompts used for classification, key points and draft replies.

## Problem-solving process

Issues found, how they were diagnosed and how they were fixed:

| Problem | Diagnosis | Fix |
|---|---|---|
| A client email ("notes from today's call") was flagged **Urgent**. | Running the sample data showed the rule matched the substring `today` in the snippet. | Match urgency keywords as whole words, in the subject only. Added regression tests. |
| Message bodies came back empty for some emails. | Gmail returns nested `multipart/*` payloads; the text part is not at the top level. | `extract_plain_text` walks the MIME tree recursively. Covered by tests. |

## Roadmap

- [x] Gmail OAuth, read unread messages, apply labels
- [x] Offline sample mode and tests
- [ ] LLM classification with key points and draft replies
- [ ] Schedule the daily run (Windows Task Scheduler / cron)
- [ ] Presentation (5-10 slides) with architecture, LLM usage, debugging and results
