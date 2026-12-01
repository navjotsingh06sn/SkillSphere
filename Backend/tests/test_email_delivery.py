import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from app.services import email_delivery, smtp


class SendGridEmailTests(unittest.IsolatedAsyncioTestCase):
    async def test_async_email_uses_sendgrid_https_sdk(self):
        client = Mock()
        client.send.return_value = SimpleNamespace(
            status_code=202,
            headers={"X-Message-Id": "sendgrid-message-id"},
        )
        with (
            patch.object(email_delivery.settings, "sendgrid_api_key", "test-api-key"),
            patch.object(email_delivery.settings, "sendgrid_from_email", "hello@example.test"),
            patch.object(email_delivery, "SendGridAPIClient", return_value=client) as client_factory,
            patch.object(email_delivery, "Mail", return_value="message") as mail_factory,
        ):
            message_id = await email_delivery.send_email(
                "candidate@example.test",
                "Interview invitation",
                "Plain text",
                "<p>HTML</p>",
            )

        self.assertEqual(message_id, "sendgrid-message-id")
        client_factory.assert_called_once_with(api_key="test-api-key")
        mail_factory.assert_called_once_with(
            from_email="hello@example.test",
            to_emails="candidate@example.test",
            subject="Interview invitation",
            plain_text_content="Plain text",
            html_content="<p>HTML</p>",
        )
        client.send.assert_called_once_with("message")

    async def test_provider_error_is_safe_and_does_not_expose_secret(self):
        client = Mock()
        client.send.side_effect = RuntimeError("never-log-this-key")
        with (
            patch.object(email_delivery.settings, "sendgrid_api_key", "never-log-this-key"),
            patch.object(email_delivery.settings, "sendgrid_from_email", "hello@example.test"),
            patch.object(email_delivery, "SendGridAPIClient", return_value=client),
            patch.object(email_delivery, "Mail", return_value="message"),
        ):
            with self.assertRaises(email_delivery.EmailDeliveryError) as error:
                await email_delivery.send_email("candidate@example.test", "Subject", "Text")

        self.assertNotIn("never-log-this-key", str(error.exception))
        self.assertIn("SendGrid", str(error.exception))

    async def test_non_success_provider_response_is_not_reported_as_sent(self):
        client = Mock()
        client.send.return_value = SimpleNamespace(status_code=401, headers={})
        with (
            patch.object(email_delivery.settings, "sendgrid_api_key", "test-api-key"),
            patch.object(email_delivery.settings, "sendgrid_from_email", "hello@example.test"),
            patch.object(email_delivery, "SendGridAPIClient", return_value=client),
            patch.object(email_delivery, "Mail", return_value="message"),
        ):
            with self.assertRaises(email_delivery.EmailDeliveryError):
                await email_delivery.send_email("candidate@example.test", "Subject", "Text")

    async def test_missing_sendgrid_configuration_fails_explicitly(self):
        with (
            patch.object(email_delivery.settings, "sendgrid_api_key", ""),
            patch.object(email_delivery.settings, "sendgrid_from_email", ""),
        ):
            with self.assertRaisesRegex(email_delivery.EmailDeliveryError, "SENDGRID_API_KEY"):
                await email_delivery.send_email("candidate@example.test", "Subject", "Text")

    async def test_sync_legacy_compatibility_interface_uses_sendgrid(self):
        client = Mock()
        client.send.return_value = SimpleNamespace(status_code=202, headers={})
        with (
            patch.object(email_delivery.settings, "sendgrid_api_key", "test-api-key"),
            patch.object(email_delivery.settings, "sendgrid_from_email", "hello@example.test"),
            patch.object(email_delivery, "SendGridAPIClient", return_value=client),
            patch.object(email_delivery, "Mail", return_value="message"),
        ):
            result = smtp.send_smtp_email_sync("candidate@example.test", "Subject", "Text")

        self.assertEqual(result, "")


if __name__ == "__main__":
    unittest.main()
