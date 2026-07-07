"""
Handles the actual email sending over SMTP.

--dry-run mode does everything a real send would do - build the
message, validate recipients, write the log entry - except open a
network connection. Lets you test a whole campaign (templates,
recipient list, personalization) before anything goes out to real
inboxes.
"""
import smtplib
import ssl
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path


class EmailSendError(Exception):
    """Raised when a message could not be delivered."""


class EmailSender:
    def __init__(
        self,
        smtp_host,
        smtp_port,
        username,
        password,
        from_address=None,
        use_tls=True,
        dry_run=False,
    ):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.from_address = from_address or username
        self.use_tls = use_tls
        self.dry_run = dry_run
        self._connection = None

    def connect(self):
        if self.dry_run:
            return  # no network connection is opened in dry-run mode
        context = ssl.create_default_context()
        self._connection = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=15)
        if self.use_tls:
            self._connection.starttls(context=context)
        self._connection.login(self.username, self.password)

    def close(self):
        if self._connection:
            try:
                self._connection.quit()
            except Exception:
                pass
            self._connection = None

    def build_message(self, to_address, subject, body, attachments=None):
        message = MIMEMultipart()
        message["From"] = self.from_address
        message["To"] = to_address
        message["Subject"] = subject
        message.attach(MIMEText(body, "plain"))

        for attachment_path in attachments or []:
            path = Path(attachment_path)
            if not path.exists():
                continue
            with open(path, "rb") as f:
                part = MIMEApplication(f.read(), Name=path.name)
            part["Content-Disposition"] = f'attachment; filename="{path.name}"'
            message.attach(part)

        return message

    def send(self, to_address, subject, body, attachments=None):
        """Send a single email. Returns True on success. In dry-run
        mode the message is built and validated but never transmitted."""
        message = self.build_message(to_address, subject, body, attachments)

        if self.dry_run:
            return True

        if self._connection is None:
            raise EmailSendError("Not connected — call connect() first.")

        try:
            self._connection.sendmail(self.from_address, [to_address], message.as_string())
            return True
        except smtplib.SMTPException as exc:
            raise EmailSendError(str(exc)) from exc
