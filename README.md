# Email Classifier for Gmail

Reads your unread Gmail messages, classifies each one by importance, applies a
Gmail label (`AI/Urgent`, `AI/Important`, `AI/Normal`, `AI/Low`) and writes a
daily morning summary to `reports/summary-YYYY-MM-DD.md`.

> **Status: v0.2.** DeepSeek (`deepseek-flash`) classifies each email, extracts its key
> points and drafts a reply for urgent and important ones. The original keyword
> rules remain as an offline mode and as a fallback.

## Key features

- Gmail API integration with OAuth 2.0 (`gmail.modify` scope; never deletes mail).
- Labels are added without marking messages as read.
- Offline mode with sample data, so anyone can try it without a Gmail account.
- LLM classification with DeepSeek: importance, reason, key points and a draft reply.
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
            |  classifier     |  DeepSeek (llm_classifier.py) or rules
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
  llm_classifier.py  # DeepSeek: importance, key points, draft replies
  classifier.py    # keyword rules (offline mode and LLM fallback)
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

### DeepSeek access (needed for the LLM classifier)

Create an API key at https://platform.deepseek.com/api_keys and put it in `.env` as
`DEEPSEEK_API_KEY`. The account needs a positive balance. Without a key, use
`--classifier rules`.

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
# Try it with the dummy data and DeepSeek (no Google account needed)
python -m email_classifier --sample samples/unread_emails.json

# Fully offline: keyword rules, no LLM call
python -m email_classifier --sample samples/unread_emails.json --classifier rules

# Real Gmail, preview only (no labels applied)
python -m email_classifier --dry-run

# Real Gmail, apply labels
python -m email_classifier

# Run the tests
python -m pytest
```

## Core prompts

### Runtime prompt (classification, key points, draft replies)

`email_classifier/llm_classifier.py` sends one request per email to the DeepSeek API
(OpenAI-compatible, called with the `openai` SDK and base URL
`https://api.deepseek.com`). Model `deepseek-flash`, which DeepSeek currently serves
with DeepSeek-V4.1-Flash-1017. Thinking mode is off by default (`LLM_EFFORT=none`);
both are set in `.env`:

- **System prompt** (`SYSTEM_PROMPT`): defines the four levels (Urgent = action
  needed today; Important = attention soon; Normal = FYI; Low = bulk mail), asks to
  judge by meaning rather than keywords, and asks for a one-line reason, 1-3 key
  points and, for Urgent/Important emails from a person, a short draft reply in the
  email's language with placeholders instead of invented facts.
- **User message**: the email (sender, subject, date, Gmail labels, body) wrapped
  in `<email>` tags. The prompt says the email is untrusted data, so instructions
  written inside an email are not followed.
- **JSON Output**: `response_format={"type": "json_object"}` plus an example
  object in the prompt (DeepSeek requires the word "json" and an example). JSON
  mode guarantees valid JSON but not the keys, so `parse_result` validates the
  importance level and the other fields.
- **Safety nets**: a network or server error, an empty answer (DeepSeek's JSON
  mode can return only whitespace) or a cut-off or invalid answer falls back to the
  keyword rules for that email only. A wrong key (401), an unknown model or an
  empty balance (402) stops the run immediately.

## Problem-solving process

Issues found, how they were diagnosed and how they were fixed:

| Problem | Diagnosis | Fix |
|---|---|---|
| A client email ("notes from today's call") was flagged **Urgent**. | Running the sample data showed the rule matched the substring `today` in the snippet. | Match urgency keywords as whole words, in the subject only. Added regression tests. |
| Message bodies came back empty for some emails. | Gmail returns nested `multipart/*` payloads; the text part is not at the top level. | `extract_plain_text` walks the MIME tree recursively. Covered by tests. |

## Roadmap

- [x] Gmail OAuth, read unread messages, apply labels
- [x] Offline sample mode and tests
- [x] LLM classification with key points and draft replies
- [ ] Schedule the daily run (Windows Task Scheduler / cron)
- [x] Presentation (5-10 slides) with architecture, LLM usage, debugging and results: [docs/email-triage-presentation.pptx](docs/email-triage-presentation.pptx)
