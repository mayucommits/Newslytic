import os
import smtplib
import html
import socket
import ssl
from email.utils import formataddr, getaddresses
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
import markdown

load_dotenv()

DEFAULT_SMTP_HOST = "smtp.gmail.com"
DEFAULT_SMTP_PORT = 465


class EmailDeliveryError(RuntimeError):
    """Raised when the configured SMTP server cannot deliver a message."""


def _setting(name: str) -> str | None:
    value = os.getenv(name)
    return value.strip() if value else None


def _recipients(recipients: list[str] | tuple[str, ...] | None, sender: str) -> list[str]:
    addresses = [sender] if recipients is None else recipients
    if isinstance(addresses, str):
        addresses = [addresses]
    if not isinstance(addresses, (list, tuple)):
        raise ValueError("recipients must be a list or tuple of email addresses")

    parsed = getaddresses([address.strip() for address in addresses if isinstance(address, str)])
    valid = [address for _, address in parsed if address and "@" in address]
    if not valid:
        raise ValueError("No valid recipients provided")
    return valid


def _header(value: str, name: str) -> str:
    if not value or "\r" in value or "\n" in value:
        raise ValueError(f"{name} must not be empty or contain line breaks")
    return value


def send_email(
    subject: str,
    body_text: str,
    body_html: str | None = None,
    recipients: list[str] | tuple[str, ...] | None = None,
) -> None:
    sender = _setting("MY_EMAIL")
    password = _setting("APP_PASSWORD")
    if not sender:
        raise ValueError("MY_EMAIL environment variable is not set")
    if not password:
        raise ValueError("APP_PASSWORD environment variable is not set")

    subject = _header(subject, "subject")
    recipient_list = _recipients(recipients, sender)
    smtp_host = _setting("SMTP_HOST") or DEFAULT_SMTP_HOST
    if smtp_host.lower() == DEFAULT_SMTP_HOST:
        # Google displays app passwords in groups, but SMTP expects the 16 letters
        # without spaces. A normal account password will not work with Gmail SMTP.
        password = password.replace(" ", "")
        if len(password) != 16:
            raise ValueError(
                "Gmail requires a 16-character App Password in APP_PASSWORD. "
                "Create one in your Google Account security settings."
            )
    try:
        smtp_port = int(_setting("SMTP_PORT") or DEFAULT_SMTP_PORT)
    except ValueError as error:
        raise ValueError("SMTP_PORT must be an integer") from error

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = formataddr(("Newslytic", sender))
    msg["To"] = ", ".join(recipient_list)
    
    part1 = MIMEText(body_text, "plain")
    msg.attach(part1)
    
    if body_html:
        part2 = MIMEText(body_html, "html")
        msg.attach(part2)
    
    try:
        with smtplib.SMTP_SSL(
            smtp_host,
            smtp_port,
            timeout=30,
            context=ssl.create_default_context(),
        ) as smtp:
            smtp.login(sender, password)
            smtp.sendmail(sender, recipient_list, msg.as_string())
    except (smtplib.SMTPException, OSError, socket.timeout) as error:
        raise EmailDeliveryError(
            f"Could not send email through {smtp_host}:{smtp_port}: {error}"
        ) from error


def markdown_to_html(markdown_text: str) -> str:
    html = markdown.markdown(markdown_text, extensions=['extra', 'nl2br'])
    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
            background-color: #ffffff;
        }}
        h2 {{
            font-size: 18px;
            font-weight: 600;
            color: #1a1a1a;
            margin-top: 24px;
            margin-bottom: 8px;
            line-height: 1.4;
        }}
        h3 {{
            font-size: 16px;
            font-weight: 600;
            color: #1a1a1a;
            margin-top: 20px;
            margin-bottom: 8px;
            line-height: 1.4;
        }}
        p {{
            margin: 8px 0;
            color: #4a4a4a;
        }}
        strong {{
            font-weight: 600;
            color: #1a1a1a;
        }}
        em {{
            font-style: italic;
            color: #666;
        }}
        a {{
            color: #0066cc;
            text-decoration: none;
            font-weight: 500;
        }}
        a:hover {{
            text-decoration: underline;
        }}
        hr {{
            border: none;
            border-top: 1px solid #e5e5e5;
            margin: 20px 0;
        }}
        .greeting {{
            font-size: 16px;
            font-weight: 500;
            color: #1a1a1a;
            margin-bottom: 12px;
        }}
        .introduction {{
            color: #4a4a4a;
            margin-bottom: 20px;
        }}
        .article-link {{
            display: inline-block;
            margin-top: 8px;
            color: #0066cc;
            font-size: 14px;
        }}
    </style>
</head>
<body>
{html}
</body>
</html>"""


def digest_to_html(digest_response) -> str:
    from app.agent.email_agent import EmailDigestResponse
    
    if not isinstance(digest_response, EmailDigestResponse):
        return markdown_to_html(digest_response.to_markdown() if hasattr(digest_response, 'to_markdown') else str(digest_response))
    
    html_parts = []
    greeting_html = markdown.markdown(digest_response.introduction.greeting, extensions=['extra', 'nl2br'])
    introduction_html = markdown.markdown(digest_response.introduction.introduction, extensions=['extra', 'nl2br'])
    html_parts.append(f'<div class="greeting">{greeting_html}</div>')
    html_parts.append(f'<div class="introduction">{introduction_html}</div>')
    html_parts.append('<hr>')
    
    for article in digest_response.articles:
        html_parts.append(f'<h3>{html.escape(article.title)}</h3>')
        summary_html = markdown.markdown(article.summary, extensions=['extra', 'nl2br'])
        html_parts.append(f'<div>{summary_html}</div>')
        html_parts.append(f'<p><a href="{html.escape(article.url)}" class="article-link">Read more →</a></p>')
        html_parts.append('<hr>')
    
    html_content = '\n'.join(html_parts)
    
    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
            background-color: #ffffff;
        }}
        h3 {{
            font-size: 16px;
            font-weight: 600;
            color: #1a1a1a;
            margin-top: 20px;
            margin-bottom: 8px;
            line-height: 1.4;
        }}
        p {{
            margin: 8px 0;
            color: #4a4a4a;
        }}
        strong {{
            font-weight: 600;
            color: #1a1a1a;
        }}
        em {{
            font-style: italic;
            color: #666;
        }}
        a {{
            color: #0066cc;
            text-decoration: none;
            font-weight: 500;
        }}
        a:hover {{
            text-decoration: underline;
        }}
        hr {{
            border: none;
            border-top: 1px solid #e5e5e5;
            margin: 20px 0;
        }}
        .greeting {{
            font-size: 16px;
            font-weight: 500;
            color: #1a1a1a;
            margin-bottom: 12px;
        }}
        .introduction {{
            color: #4a4a4a;
            margin-bottom: 20px;
        }}
        .article-link {{
            display: inline-block;
            margin-top: 8px;
            color: #0066cc;
            font-size: 14px;
        }}
        .greeting p {{
            margin: 0;
        }}
        .introduction p {{
            margin: 0;
        }}
        div {{
            margin: 8px 0;
            color: #4a4a4a;
        }}
        div p {{
            margin: 4px 0;
        }}
    </style>
</head>
<body>
{html_content}
</body>
</html>"""


def send_email_to_self(subject: str, body: str):
    sender = _setting("MY_EMAIL")
    if not sender:
        raise ValueError("MY_EMAIL environment variable is not set. Please set it in your .env file.")
    send_email(subject, body, recipients=[sender])


if __name__ == "__main__":
    send_email_to_self("Test from Python", "Hello from my script.")
