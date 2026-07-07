"""
Generates a sample recipients CSV so you can try the tool immediately
without needing a real mailing list.

Usage:
    python examples/generate_sample_recipients.py
"""
import pandas as pd

SAMPLE_RECIPIENTS = [
    {"name": "Ayesha Khan", "email": "ayesha.khan@example.com", "company": "Khan Textiles", "product": "Cotton Sample Pack"},
    {"name": "Bilal Ahmed", "email": "bilal.ahmed@example.com", "company": "Ahmed Traders", "product": "Bulk Order #4471"},
    {"name": "Sara Malik", "email": "sara.malik@example.com", "company": "Malik Retail Group", "product": "Seasonal Catalog"},
    {"name": "Usman Tariq", "email": "usman.tariq@example.com", "company": "Tariq Logistics", "product": "Freight Package"},
    {"name": "Hina Raza", "email": "hina.raza@example.com", "company": "Raza Consulting", "product": "Advisory Retainer"},
    {"name": "Omar Farooq", "email": "omar.farooq@example.com", "company": "Farooq Exports", "product": "Export Documentation"},
]


def generate_sample_csv(output_path="sample_recipients.csv"):
    df = pd.DataFrame(SAMPLE_RECIPIENTS)
    df.to_csv(output_path, index=False)
    print(f"Wrote {len(df)} sample recipients to {output_path}")


if __name__ == "__main__":
    generate_sample_csv()
