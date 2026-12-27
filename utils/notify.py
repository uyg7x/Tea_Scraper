"""Send the report by Telegram and/or email, configured through .env."""
import logging
import os
import smtplib
from email.message import EmailMessage

import requests

logger = logging.getLogger(__name__)


def send_telegram(text: str) -> None:
    url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage"
    chunk = ""
    for line in text.splitlines(keepends=True) + [None]:
        if line is None or len(chunk) + len(line) > 4000:
            if chunk.strip():
                resp = requests.post(url, json={
                    "chat_id": os.environ["TELEGRAM_CHAT_ID"],
                    "text": chunk,
                    "disable_web_page_preview": True,
                }, timeout=30)
                if not resp.ok:  # don't raise_for_status: its message includes the token
                    raise RuntimeError(f"Telegram returned {resp.status_code}")
            chunk = ""
        if line is not None:
            chunk += line[:4000]


def send_email(subject: str, text: str) -> None:
    msg = EmailMessage()
    msg["From"] = os.environ["SMTP_USER"]
    msg["To"] = os.environ.get("ALERT_TO") or os.environ["SMTP_USER"]
    msg["Subject"] = subject
    msg.set_content(text)
    with smtplib.SMTP(os.environ.get("SMTP_SERVER", "smtp.gmail.com"),
                      int(os.environ.get("SMTP_PORT", "587")), timeout=30) as server:
        server.starttls()
        server.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        server.send_message(msg)


def send_report(subject: str, text: str) -> tuple[list[str], list[str]]:
    """Return (channels that worked, channels that failed)."""
    channels = []
    if os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_CHAT_ID"):
        channels.append(("Telegram", lambda: send_telegram(text)))
    if os.getenv("SMTP_USER") and os.getenv("SMTP_PASSWORD"):
        channels.append(("email", lambda: send_email(subject, text)))
    sent, failed = [], []
    for name, send in channels:
        try:
            send()
            sent.append(name)
        except Exception as e:
            logger.error(f"{name} failed: {type(e).__name__}")
            failed.append(name)
    return sent, failed
