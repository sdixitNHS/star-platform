import smtplib
import re
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os


def _html_to_plain(html: str) -> str:
    """Rudimentary HTML → plain-text conversion for the fallback part."""
    # Remove style/script blocks
    text = re.sub(r'<(style|script)[^>]*>.*?</(style|script)>', '', html, flags=re.DOTALL | re.IGNORECASE)
    # Replace common block tags with newlines
    text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'</(p|div|li|tr|h[1-6])>', '\n', text, flags=re.IGNORECASE)
    # Strip all remaining tags
    text = re.sub(r'<[^>]+>', '', text)
    # Collapse whitespace
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def send_html_email(to_email: str, subject: str, html_content: str):
    """
    Sends an HTML email using the SMTP credentials configured in the environment variables.
    Expects os.environ["SMTP_EMAIL"] and os.environ["SMTP_PASSWORD"].
    Standardized on Gmail SMTP (smtp.gmail.com:465) for SSL.

    A plain-text alternative is automatically derived from the HTML so the
    message is a well-formed multipart/alternative, which improves deliverability
    and avoids spam-filter rejection of HTML-only messages.
    """
    try:
        # Load credentials safely
        sender_email = os.getenv("SMTP_EMAIL")
        sender_password = os.getenv("SMTP_PASSWORD")

        if not sender_email or not sender_password:
            return False, "SMTP credentials missing. Please add SMTP_EMAIL and SMTP_PASSWORD to your .env file."

        # Build a proper multipart/alternative message with BOTH parts
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = sender_email
        msg['To'] = to_email
        # Reply-To keeps the conversation anchored to the sender inbox
        msg['Reply-To'] = sender_email

        # Part 1 – plain text (required for proper multipart/alternative)
        plain_text = _html_to_plain(html_content)
        part_plain = MIMEText(plain_text, 'plain', 'utf-8')

        # Part 2 – HTML (preferred; shown by clients that support it)
        part_html = MIMEText(html_content, 'html', 'utf-8')

        # Attach plain first, then HTML — RFC 2046 says the LAST part is preferred
        msg.attach(part_plain)
        msg.attach(part_html)

        # Connect to Gmail SMTP over SSL
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, [to_email], msg.as_string())

        return True, f"Email sent successfully to {to_email}!"

    except smtplib.SMTPAuthenticationError:
        return False, (
            "Authentication failed. If using Gmail, ensure you are using a 16-digit "
            "App Password, not your standard password."
        )
    except smtplib.SMTPRecipientsRefused as e:
        return False, f"Recipient address refused by server: {e}"
    except smtplib.SMTPException as e:
        return False, f"SMTP error: {str(e)}"
    except Exception as e:
        return False, f"Failed to send email: {str(e)}"
