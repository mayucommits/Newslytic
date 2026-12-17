import os
import smtplib
import unittest
from unittest.mock import patch

from app.services.email import EmailDeliveryError, send_email
from app.agent.curator_agent import CuratorAgent, RankedArticle, RankedDigestList


class FakeSMTP:
    instances = []

    def __init__(self, host, port, *, timeout, context):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.context = context
        self.login_args = None
        self.sent = None
        self.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def login(self, sender, password):
        self.login_args = (sender, password)

    def sendmail(self, sender, recipients, message):
        self.sent = (sender, recipients, message)


class EmailTests(unittest.TestCase):
    def setUp(self):
        FakeSMTP.instances.clear()
        self.environment = patch.dict(
            os.environ,
            {
                "MY_EMAIL": "sender@example.com",
                "APP_PASSWORD": "app-password",
                "SMTP_HOST": "smtp.example.com",
                "SMTP_PORT": "465",
            },
            clear=False,
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)

    @patch("app.services.email.smtplib.SMTP_SSL", FakeSMTP)
    def test_sends_multipart_message_to_valid_recipients(self):
        send_email(
            "Daily digest",
            "Plain text",
            "<p>HTML</p>",
            recipients=["Reader <reader@example.com>"],
        )

        smtp = FakeSMTP.instances[0]
        self.assertEqual((smtp.host, smtp.port, smtp.timeout), ("smtp.example.com", 465, 30))
        self.assertEqual(smtp.login_args, ("sender@example.com", "app-password"))
        self.assertEqual(smtp.sent[1], ["reader@example.com"])
        self.assertIn("multipart/alternative", smtp.sent[2])
        self.assertIn("<p>HTML</p>", smtp.sent[2])

    def test_rejects_header_injection(self):
        with self.assertRaises(ValueError):
            send_email("safe\r\nBcc: attacker@example.com", "body")

    def test_rejects_invalid_gmail_app_password(self):
        os.environ["SMTP_HOST"] = "smtp.gmail.com"
        with self.assertRaisesRegex(ValueError, "16-character App Password"):
            send_email("Daily digest", "body")

    @patch("app.services.email.smtplib.SMTP_SSL", side_effect=smtplib.SMTPException("rejected"))
    def test_normalizes_smtp_failures(self, _smtp):
        with self.assertRaises(EmailDeliveryError):
            send_email("Daily digest", "body")

    @patch("app.agent.curator_agent.generate_structured_response")
    def test_curator_returns_article_list(self, generate):
        generate.return_value = RankedDigestList(
            articles=[
                RankedArticle(
                    digest_id="openai:1",
                    relevance_score=9.0,
                    rank=1,
                    reasoning="Relevant",
                )
            ]
        )
        agent = CuratorAgent(
            {
                "name": "Reader",
                "background": "Engineer",
                "expertise_level": "advanced",
                "interests": ["AI"],
                "preferences": {"format": "concise"},
            }
        )

        ranked = agent.rank_digests(
            [{"id": "openai:1", "title": "Title", "summary": "Summary", "article_type": "openai"}]
        )

        self.assertIsInstance(ranked, list)
        self.assertEqual(ranked[0].digest_id, "openai:1")


if __name__ == "__main__":
    unittest.main()
