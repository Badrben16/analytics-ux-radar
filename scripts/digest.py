"""Export digest and optionally send to explicitly configured destinations."""
import argparse
import json
import os
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path
import requests

from digest import make_digest

ROOT = Path(__file__).resolve().parents[1]


def send_teams(text):
    url = os.environ["RADAR_TEAMS_WEBHOOK"]
    if not url.startswith("https://"):
        raise ValueError("Teams webhook must use HTTPS")
    payload = {"type": "message", "attachments": [{
        "contentType": "application/vnd.microsoft.card.adaptive", "contentUrl": None,
        "content": {"type": "AdaptiveCard", "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                    "version": "1.2", "body": [{"type": "TextBlock", "text": text[:18000], "wrap": True}]}
    }]}
    response = requests.post(url, json=payload, timeout=(5, 25))
    if not response.ok:
        raise RuntimeError(f"Teams delivery failed (HTTP {response.status_code})")


def send_email(text):
    host = os.environ["RADAR_SMTP_HOST"]
    sender = os.environ["RADAR_SMTP_FROM"]
    recipients = [s.strip() for s in os.environ["RADAR_SMTP_TO"].split(",") if s.strip()]
    if not recipients:
        raise ValueError("No email recipient configured")
    msg = EmailMessage()
    msg["Subject"] = "Radar 369 — Briefing métier"
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg.set_content(text)
    port = int(os.getenv("RADAR_SMTP_PORT", "587"))
    context = ssl.create_default_context()
    with smtplib.SMTP(host, port, timeout=30) as client:
        client.ehlo()
        client.starttls(context=context)
        client.ehlo()
        user = os.getenv("RADAR_SMTP_USER")
        if user:
            client.login(user, os.environ["RADAR_SMTP_PASSWORD"])
        client.send_message(msg)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="radar369-digest.md")
    parser.add_argument("--send", action="store_true", help="Send only to configured Teams/SMTP destinations")
    args = parser.parse_args()
    news = json.loads((ROOT / "data/news.json").read_text(encoding="utf-8"))
    jobs = json.loads((ROOT / "data/jobs.json").read_text(encoding="utf-8"))
    text = make_digest(news, jobs)
    Path(args.output).write_text(text, encoding="utf-8")
    print("Digest exported.")
    if args.send:
        enabled = False
        for key, sender in (("RADAR_TEAMS_WEBHOOK", send_teams), ("RADAR_SMTP_HOST", send_email)):
            if os.getenv(key):
                enabled = True
                try:
                    sender(text)
                except Exception:
                    raise RuntimeError(f"Delivery failed for {key}; check configuration") from None
        if not enabled:
            raise RuntimeError("No digest destination configured")


if __name__ == "__main__":
    main()
