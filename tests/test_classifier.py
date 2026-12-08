from email_classifier.classifier import classify
from email_classifier.models import Email, Importance


def make_email(**overrides) -> Email:
    data = dict(id="1", thread_id="t1", sender="Jane <jane@example.com>",
                subject="Hello", date="", snippet="Just checking in.")
    data.update(overrides)
    return Email(**data)


def test_urgent_keyword_wins():
    assert classify(make_email(subject="URGENT: please review")).importance is Importance.URGENT


def test_newsletter_sender_is_low():
    email = make_email(sender="News <newsletter@example.com>")
    assert classify(email).importance is Importance.LOW


def test_gmail_important_label():
    email = make_email(label_ids=["IMPORTANT"])
    assert classify(email).importance is Importance.IMPORTANT


def test_default_is_normal():
    assert classify(make_email()).importance is Importance.NORMAL


def test_urgency_word_in_body_only_does_not_trigger():
    email = make_email(subject="Meeting notes", snippet="Notes from today's call.")
    assert classify(email).importance is Importance.NORMAL


def test_keyword_inside_another_word_does_not_trigger():
    assert classify(make_email(subject="Todayville newsletter")).importance is Importance.NORMAL
