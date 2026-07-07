"""
SQLite logging for email campaigns.

Every recipient gets a row: whether the send succeeded, when it
happened, and why it failed if it didn't. report.py reads from this
table to build the summary chart.
"""
import sqlite3
from datetime import datetime


class CampaignLogger:
    def __init__(self, db_path="campaign_log.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS campaign_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    campaign_name TEXT,
                    recipient_email TEXT,
                    recipient_name TEXT,
                    subject TEXT,
                    status TEXT,
                    error_message TEXT,
                    timestamp TEXT
                )
                """
            )

    def log(
        self,
        campaign_name,
        recipient_email,
        recipient_name,
        subject,
        status,
        error_message=None,
    ):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO campaign_log (
                    campaign_name, recipient_email, recipient_name,
                    subject, status, error_message, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    campaign_name,
                    recipient_email,
                    recipient_name,
                    subject,
                    status,
                    error_message,
                    datetime.now().isoformat(),
                ),
            )

    def fetch_campaign(self, campaign_name=None):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            if campaign_name:
                rows = conn.execute(
                    "SELECT * FROM campaign_log WHERE campaign_name = ?",
                    (campaign_name,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM campaign_log").fetchall()
            return [dict(r) for r in rows]
