"""
Command-line interface for the Email Automation System.

Example (dry run — safe, sends nothing):
    python main.py recipients.csv templates/welcome_email.txt --dry-run --report

Example (real send):
    export SMTP_HOST=smtp.gmail.com
    export SMTP_USER=you@yourbusiness.com
    export SMTP_PASSWORD=your-app-password
    python main.py recipients.csv templates/welcome_email.txt \\
        --campaign-name "spring-launch" --report
"""
import argparse
import os
import time
from pathlib import Path

import pandas as pd

from .database import CampaignLogger
from .mailer import EmailSendError, EmailSender
from .report import generate_report
from .template_engine import Template


def build_parser():
    parser = argparse.ArgumentParser(
        prog="email-automation",
        description="Send personalized, templated email campaigns to a list "
        "of recipients, with full logging and a results report.",
    )
    parser.add_argument("recipients_csv", help="CSV file with recipient data (must include an 'email' column)")
    parser.add_argument("template_file", help="Path to a .txt template (see templates/ for an example)")
    parser.add_argument("--campaign-name", default="default-campaign", help="Name for this campaign, used in logs and reports")
    parser.add_argument("--smtp-host", default=os.environ.get("SMTP_HOST"), help="SMTP server host (or set the SMTP_HOST env var)")
    parser.add_argument("--smtp-port", type=int, default=int(os.environ.get("SMTP_PORT", 587)), help="SMTP server port (default: 587)")
    parser.add_argument("--smtp-user", default=os.environ.get("SMTP_USER"), help="SMTP username (or set the SMTP_USER env var)")
    parser.add_argument("--smtp-password", default=os.environ.get("SMTP_PASSWORD"), help="SMTP password (or set the SMTP_PASSWORD env var — recommended, so it never ends up in shell history)")
    parser.add_argument("--from-address", help="From address (defaults to --smtp-user)")
    parser.add_argument("--unsubscribe-csv", help="CSV of emails to exclude from this send")
    parser.add_argument("--delay", type=float, default=1.0, help="Seconds to wait between sends, to stay within provider rate limits (default: 1.0)")
    parser.add_argument("--dry-run", action="store_true", help="Build, personalize, and log every email WITHOUT actually sending it")
    parser.add_argument("--report", action="store_true", help="Generate a visual report.png after the campaign")
    parser.add_argument("--db", default="campaign_log.db", help="Path to the SQLite log database")
    return parser


def load_recipients(csv_path, unsubscribe_csv=None):
    df = pd.read_csv(csv_path)
    if "email" not in df.columns:
        raise ValueError("Recipients CSV must include an 'email' column")

    if unsubscribe_csv and Path(unsubscribe_csv).exists():
        unsub_df = pd.read_csv(unsubscribe_csv)
        unsub_emails = set(unsub_df["email"].str.lower())
        before = len(df)
        df = df[~df["email"].str.lower().isin(unsub_emails)]
        skipped = before - len(df)
        if skipped:
            print(f"Skipping {skipped} recipient(s) found in the unsubscribe list.")

    return df


def run_campaign(args):
    template = Template.from_file(args.template_file)
    recipients = load_recipients(args.recipients_csv, args.unsubscribe_csv)

    needed_fields = template.find_placeholders()
    missing_columns = needed_fields - set(recipients.columns) - {"email"}
    if missing_columns:
        print(f"Warning: template uses placeholders not found in the CSV: {missing_columns}")
        print("Those will render as blank for every recipient.\n")

    if not args.dry_run and not all([args.smtp_host, args.smtp_user, args.smtp_password]):
        raise ValueError(
            "SMTP host/user/password are required unless you pass --dry-run. "
            "Set them via --smtp-host/--smtp-user/--smtp-password or the "
            "SMTP_HOST/SMTP_USER/SMTP_PASSWORD environment variables."
        )

    sender = EmailSender(
        smtp_host=args.smtp_host,
        smtp_port=args.smtp_port,
        username=args.smtp_user,
        password=args.smtp_password,
        from_address=args.from_address,
        dry_run=args.dry_run,
    )
    logger = CampaignLogger(args.db)

    mode = "DRY RUN (nothing will actually be sent)" if args.dry_run else "LIVE"
    print(f"Starting campaign '{args.campaign_name}' — {len(recipients)} recipient(s) — mode: {mode}\n")

    sender.connect()
    sent_count, failed_count = 0, 0

    try:
        for _, row in recipients.iterrows():
            data = row.to_dict()
            rendered = template.render(data)
            recipient_name = data.get("name", data["email"])

            try:
                sender.send(data["email"], rendered["subject"], rendered["body"])
                logger.log(
                    args.campaign_name, data["email"], recipient_name,
                    rendered["subject"], status="sent",
                )
                sent_count += 1
                print(f"  [OK]     {data['email']:35s} {rendered['subject']}")
            except EmailSendError as exc:
                logger.log(
                    args.campaign_name, data["email"], recipient_name,
                    rendered["subject"], status="failed", error_message=str(exc),
                )
                failed_count += 1
                print(f"  [FAILED] {data['email']:35s} {exc}")

            time.sleep(args.delay)
    finally:
        sender.close()

    print(f"\nDone. Sent: {sent_count}  Failed: {failed_count}")
    print(f"Log saved to: {args.db}")

    if args.report:
        summary = generate_report(args.db, campaign_name=args.campaign_name)
        if summary:
            print("\n--- Report Summary ---")
            for key, value in summary.items():
                print(f"  {key}: {value}")
            print("  Chart saved to: report.png")


def main():
    args = build_parser().parse_args()
    run_campaign(args)


if __name__ == "__main__":
    main()
