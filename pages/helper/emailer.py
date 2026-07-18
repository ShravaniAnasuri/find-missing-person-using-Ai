"""Disabled email notification helper.

Outgoing email is intentionally disabled because the configured mail account was
being abused. These functions remain as safe no-ops for any older imports.
"""


def get_email_config_status() -> dict:
    """Return disabled status for UI diagnostics."""
    return {
        "configured": False,
        "disabled": True,
        "missing": [],
        "host": None,
        "port": None,
        "user": None,
        "fallback_recipient": None,
    }


def send_email(to_email: str, subject: str, body: str) -> bool:
    """Do not send email."""
    print("[emailer] Email sending is disabled.")
    return False


def send_match_notification(case_id: str, case_details: tuple) -> bool:
    """Do not send match notifications."""
    print("[emailer] Match email notifications are disabled.")
    return False
