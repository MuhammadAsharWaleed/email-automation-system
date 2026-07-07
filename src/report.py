"""
Turns a campaign's SQLite log into a one-page visual report: emails
sent vs failed, a timeline of send activity, and the most common
failure reasons - built with pandas and Matplotlib.
"""
import sqlite3

import matplotlib.pyplot as plt
import pandas as pd


def load_log(db_path="campaign_log.db", campaign_name=None):
    with sqlite3.connect(db_path) as conn:
        if campaign_name:
            return pd.read_sql_query(
                "SELECT * FROM campaign_log WHERE campaign_name = ?",
                conn,
                params=(campaign_name,),
            )
        return pd.read_sql_query("SELECT * FROM campaign_log", conn)


def generate_report(db_path="campaign_log.db", campaign_name=None, output_path="report.png"):
    df = load_log(db_path, campaign_name)
    if df.empty:
        print("No campaign history found — send a campaign first.")
        return None

    df["timestamp"] = pd.to_datetime(df["timestamp"])

    fig, axes = plt.subplots(2, 2, figsize=(12, 9))
    title = "Email Campaign Report" + (f": {campaign_name}" if campaign_name else "")
    fig.suptitle(title, fontsize=15, fontweight="bold")

    # 1. Sent vs failed
    status_counts = df["status"].value_counts()
    palette = {"sent": "#4CAF50", "failed": "#E53935"}
    axes[0, 0].pie(
        status_counts.values,
        labels=status_counts.index,
        autopct="%1.0f%%",
        startangle=90,
        colors=[palette.get(s, "#999999") for s in status_counts.index],
    )
    axes[0, 0].set_title("Send Outcome")

    # 2. Cumulative sends over time
    df_sorted = df.sort_values("timestamp")
    axes[0, 1].plot(df_sorted["timestamp"], range(1, len(df_sorted) + 1), marker="o", color="steelblue")
    axes[0, 1].set_title("Cumulative Emails Processed")
    axes[0, 1].set_xlabel("Time")
    axes[0, 1].set_ylabel("Emails processed")
    axes[0, 1].tick_params(axis="x", rotation=30)

    # 3. Top failure reasons (if any)
    failures = df[df["status"] == "failed"]
    if not failures.empty:
        reason_counts = failures["error_message"].value_counts().head(5)
        axes[1, 0].barh(reason_counts.index.astype(str), reason_counts.values, color="#E53935")
        axes[1, 0].set_title("Top Failure Reasons")
        axes[1, 0].set_xlabel("Count")
    else:
        axes[1, 0].text(0.5, 0.5, "No failures", ha="center", va="center", fontsize=13)
        axes[1, 0].set_title("Top Failure Reasons")
        axes[1, 0].axis("off")

    # 4. Emails per campaign (useful if a db has more than one campaign in it)
    campaign_counts = df["campaign_name"].value_counts()
    axes[1, 1].bar(campaign_counts.index.astype(str), campaign_counts.values, color="darkorange")
    axes[1, 1].set_title("Emails per Campaign")
    axes[1, 1].tick_params(axis="x", rotation=30)
    axes[1, 1].set_ylabel("Emails")

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(output_path, dpi=150)
    plt.close()

    summary = {
        "total_emails": int(len(df)),
        "sent": int((df["status"] == "sent").sum()),
        "failed": int((df["status"] == "failed").sum()),
        "success_rate_pct": round(float((df["status"] == "sent").mean() * 100), 2),
    }
    return summary
