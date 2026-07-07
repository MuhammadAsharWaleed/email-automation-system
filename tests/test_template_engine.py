"""
Unit tests for the template engine and dry-run email sending.

Run with:
    pytest tests/
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.mailer import EmailSender
from src.template_engine import Template


def write_temp_template(content):
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False)
    tmp.write(content)
    tmp.close()
    return tmp.name


def test_template_parses_subject_and_body():
    path = write_temp_template("Subject: Hello {{name}}\n\nHi {{name}}, welcome to {{company}}.")
    template = Template.from_file(path)
    assert template.subject == "Hello {{name}}"
    assert "welcome to {{company}}" in template.body


def test_template_renders_placeholders():
    path = write_temp_template("Subject: Hello {{name}}\n\nHi {{name}}, welcome to {{company}}.")
    template = Template.from_file(path)
    rendered = template.render({"name": "Sara", "company": "Acme"})
    assert rendered["subject"] == "Hello Sara"
    assert rendered["body"] == "Hi Sara, welcome to Acme."


def test_template_handles_missing_fields_gracefully():
    path = write_temp_template("Subject: Hi {{name}}\n\nWelcome, {{name}}! Your code is {{code}}.")
    template = Template.from_file(path)
    rendered = template.render({"name": "Ali"})
    assert rendered["body"] == "Welcome, Ali! Your code is ."


def test_find_placeholders():
    path = write_temp_template("Subject: Hi {{name}}\n\nYour company is {{company}}.")
    template = Template.from_file(path)
    assert template.find_placeholders() == {"name", "company"}


def test_template_rejects_missing_subject_line():
    path = write_temp_template("Hi {{name}}, welcome!")
    try:
        Template.from_file(path)
        assert False, "Expected a ValueError for a missing Subject: line"
    except ValueError:
        pass


def test_dry_run_sender_does_not_require_connection():
    sender = EmailSender(
        smtp_host="smtp.example.com", smtp_port=587,
        username="user@example.com", password="fake", dry_run=True,
    )
    sender.connect()  # should be a no-op in dry-run mode
    result = sender.send("someone@example.com", "Test subject", "Test body")
    assert result is True
    sender.close()


def test_message_building_includes_correct_fields():
    sender = EmailSender(
        smtp_host="smtp.example.com", smtp_port=587,
        username="me@example.com", password="fake", dry_run=True,
    )
    msg = sender.build_message("them@example.com", "Hello", "Body text")
    assert msg["To"] == "them@example.com"
    assert msg["From"] == "me@example.com"
    assert msg["Subject"] == "Hello"
