"""
Email notification helper.

Reads SMTP config from .env or environment variables:
  SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD

Recipient is the complainant_email stored on the case.
Falls back to NOTIFY_EMAIL if complainant email is not set.
"""

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def _load_dotenv_if_present() -> None:
    """Load simple key=value pairs from .env without requiring python-dotenv."""
    env_path = ".env"
    if not os.path.exists(env_path):
        return

    with open(env_path, encoding="utf-8") as env_file:
        for raw_line in env_file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def get_email_config_status() -> dict:
    """Return SMTP configuration readiness for UI diagnostics."""
    _load_dotenv_if_present()
    smtp_host = os.environ.get("SMTP_HOST")
    smtp_port = os.environ.get("SMTP_PORT", "587")
    smtp_user = os.environ.get("SMTP_USER")
    smtp_password = os.environ.get("SMTP_PASSWORD")
    notify_email = os.environ.get("NOTIFY_EMAIL")

    missing = [
        name
        for name, value in {
            "SMTP_HOST": smtp_host,
            "SMTP_PORT": smtp_port,
            "SMTP_USER": smtp_user,
            "SMTP_PASSWORD": smtp_password,
        }.items()
        if not value
    ]

    return {
        "configured": not missing,
        "missing": missing,
        "host": smtp_host,
        "port": smtp_port,
        "user": smtp_user,
        "fallback_recipient": notify_email,
    }


def send_email(to_email: str, subject: str, body: str) -> bool:
    """Send a plain-text email using SMTP settings from .env/environment."""
    status = get_email_config_status()
    if not status["configured"]:
        print(f"[emailer] SMTP config missing: {', '.join(status['missing'])}")
        return False

    if not to_email:
        print("[emailer] Recipient email missing.")
        return False

    try:
        smtp_port = int(status["port"] or 587)
        msg = MIMEMultipart()
        msg["From"] = status["user"]
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP(status["host"], smtp_port) as server:
            server.ehlo()
            server.starttls()
            server.login(status["user"], os.environ.get("SMTP_PASSWORD"))
            server.sendmail(status["user"], to_email, msg.as_string())

        print(f"[emailer] Email sent to {to_email}")
        return True
    except Exception as exc:
        print(f"[emailer] Failed to send email: {exc}")
        return False


def send_match_notification(case_id: str, case_details: tuple) -> bool:
    """
    Send an email when a missing person case has been matched.

    Args:
        case_id: The registered case UUID.
        case_details: Tuple of (name, complainant_mobile, complainant_email, age, last_seen, birth_marks).

    Returns:
        True if email was sent, False otherwise.
    """
    _load_dotenv_if_present()
    status = get_email_config_status()
    if not status["configured"]:
        print(f"[emailer] SMTP config missing: {', '.join(status['missing'])}")
        return False

    name = case_details[0] if case_details else "Unknown"
    complainant_email = case_details[2] if len(case_details) > 2 else None
    age = case_details[3] if len(case_details) > 3 else "N/A"
    last_seen = case_details[4] if len(case_details) > 4 else "N/A"

    # Priority: send to reporter's email if provided, otherwise fall back to both teacher emails
    recipients = []
    if complainant_email:
        recipients.append(complainant_email)
    else:
        # Only if no reporter email, send to both teacher emails
        if status["fallback_recipient"]:
            recipients.append(status["fallback_recipient"])
        secondary_email = os.environ.get("SECONDARY_NOTIFY_EMAIL")
        if secondary_email:
            recipients.append(secondary_email)
    
    if not recipients:
        print("[emailer] No recipient email available.")
        return False

    subject = f"Match Found - {name}"
    body = f"""Hello,

A match has been found for the following missing person case registered in the system.

Case Details:
  Name      : {name}
  Age       : {age}
  Last Seen : {last_seen}
  Case ID   : {case_id}

Please log in to the Missing Person Tracking System to review and confirm the match.

--
This is an automated notification. Please do not reply to this email.
"""
    # Send to all recipients
    all_sent = True
    for recipient in recipients:
        sent = send_email(recipient, subject, body)
        if not sent:
            all_sent = False
    
    return all_sent
