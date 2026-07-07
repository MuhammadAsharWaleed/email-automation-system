"""
Entry point for the Email Automation System.

Usage:
    python main.py <recipients_csv> <template_file> [options]

Run `python main.py --help` to see all available options.
"""
from src.cli import main

if __name__ == "__main__":
    main()
