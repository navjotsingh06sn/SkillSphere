"""Deprecated import compatibility; all delivery uses SendGrid HTTPS."""

from app.services.email_delivery import EmailDeliveryError, send_email_sync
from app.services.email_delivery import send_email as _send_email


def send_smtp_email_sync(
    recipient: str,
    subject: str,
    text_content: str,
    html_content: str | None = None,
) -> str:
    return send_email_sync(recipient, subject, text_content, html_content)


async def send_smtp_email(
    recipient: str,
    subject: str,
    text_content: str,
    html_content: str | None = None,
) -> str:
    return await _send_email(recipient, subject, text_content, html_content)
