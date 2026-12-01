"""SendGrid HTTPS email delivery for SkillSphere."""

import asyncio
import logging
from typing import Any

from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from app.config import settings

logger = logging.getLogger(__name__)


class EmailDeliveryError(RuntimeError):
    """Safe, user-displayable email delivery failure."""


def send_email_sync(
    recipient: str,
    subject: str,
    text_content: str,
    html_content: str | None = None,
) -> str:
    api_key = settings.sendgrid_api_key.strip()
    sender = settings.sendgrid_from_email.strip()
    if not api_key:
        raise EmailDeliveryError("SENDGRID_API_KEY is not configured.")
    if not sender:
        raise EmailDeliveryError("SENDGRID_FROM_EMAIL is not configured.")
    if not recipient or not recipient.strip():
        raise EmailDeliveryError("The recipient email address is empty.")

    message = Mail(
        from_email=sender,
        to_emails=recipient.strip(),
        subject=subject,
        plain_text_content=text_content,
        html_content=html_content,
    )

    try:
        # SendGrid's official SDK posts to its HTTPS Web API (port 443).
        response = SendGridAPIClient(api_key=api_key).send(message)
    except Exception as exc:
        status_code = getattr(exc, "status_code", None)
        safe_status = status_code if isinstance(status_code, int) and 100 <= status_code <= 599 else "unknown"
        logger.warning(
            "SendGrid API request failed (exception_type=%s, status=%s).",
            type(exc).__name__,
            safe_status,
        )
        raise EmailDeliveryError(
            "SendGrid could not accept the email. Check the API key, verified sender, and provider status."
        ) from None

    status_code = getattr(response, "status_code", None)
    if not isinstance(status_code, int) or not 200 <= status_code < 300:
        safe_status = status_code if isinstance(status_code, int) and 100 <= status_code <= 599 else "unknown"
        logger.warning("SendGrid rejected the email (status=%s).", safe_status)
        raise EmailDeliveryError(
            "SendGrid could not accept the email. Check the API key, verified sender, and provider status."
        )

    headers: Any = getattr(response, "headers", {})
    message_id = ""
    if hasattr(headers, "get"):
        message_id = headers.get("X-Message-Id", "") or headers.get("x-message-id", "")
    return message_id if isinstance(message_id, str) else ""


async def send_email(
    recipient: str,
    subject: str,
    text_content: str,
    html_content: str | None = None,
) -> str:
    return await asyncio.to_thread(
        send_email_sync,
        recipient,
        subject,
        text_content,
        html_content,
    )


# Preserve established import names for integrations that have not migrated yet.
send_resend_email_sync = send_email_sync
send_resend_email = send_email
