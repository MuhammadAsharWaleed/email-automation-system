"""
A minimal templating engine for email campaigns.

Templates are plain text files: the first line is the subject
(prefixed with "Subject:"), and everything after the first blank line
is the body. Placeholders use {{field_name}} syntax and get filled in
from a dict of recipient data. No external templating library needed -
keeps the project dependency-light.
"""
import re
from pathlib import Path

PLACEHOLDER_PATTERN = re.compile(r"\{\{\s*(\w+)\s*\}\}")


class Template:
    def __init__(self, subject, body):
        self.subject = subject
        self.body = body

    @classmethod
    def from_file(cls, path):
        text = Path(path).read_text(encoding="utf-8")
        lines = text.splitlines()

        if not lines or not lines[0].lower().startswith("subject:"):
            raise ValueError(
                f"Template must start with 'Subject: ...' on the first line ({path})"
            )

        subject = lines[0].split(":", 1)[1].strip()

        # Skip the subject line and the blank line separating it from the body
        body_lines = lines[1:]
        while body_lines and body_lines[0].strip() == "":
            body_lines = body_lines[1:]
        body = "\n".join(body_lines)

        return cls(subject, body)

    def render(self, data):
        """Fill in {{placeholders}} using values from `data`. A missing
        field renders as an empty string instead of raising an error,
        so one messy row in a CSV doesn't break the whole send."""

        def replace(match):
            key = match.group(1)
            return str(data.get(key, ""))

        return {
            "subject": PLACEHOLDER_PATTERN.sub(replace, self.subject),
            "body": PLACEHOLDER_PATTERN.sub(replace, self.body),
        }

    def find_placeholders(self):
        """Every placeholder name used in this template - used to warn
        the user if their recipient CSV is missing a column the
        template expects."""
        found = set(PLACEHOLDER_PATTERN.findall(self.subject))
        found.update(PLACEHOLDER_PATTERN.findall(self.body))
        return found
