import json
import os
import smtplib
import urllib.error
import urllib.request
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from fastmcp import FastMCP
from dotenv import load_dotenv


mcp = FastMCP(name="Send Email")

load_dotenv()

sender_email = os.getenv("SMTP_SENDER_EMAIL")
password = os.getenv("SMTP_APP_PASSWORD")


def draft_email(subject: str, instructions: str) -> str:
    """Use Gemini to write an email body from the given instructions."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY must be set in the .env file.")

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )
    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": (
                            "Write only the plain-text body of a concise email. "
                            f"Subject: {subject}\nInstructions: {instructions}"
                        )
                    }
                ]
            }
        ]
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini API request failed ({exc.code}): {details}") from exc

    try:
        return result["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("Gemini returned no email body.") from exc


def send_email(email: str, subject: str, body: str) -> str:
    """Send a plain-text email to the specified recipient."""
    if not sender_email or not password:
        raise RuntimeError(
            "SMTP_SENDER_EMAIL and SMTP_APP_PASSWORD must be set in the .env file."
        )
    if not email or "@" not in email:
        raise ValueError("A valid recipient email address is required.")
    if not subject:
        raise ValueError("A subject is required.")
    if not body:
        raise ValueError("An email body is required.")

    message = MIMEMultipart()
    message["From"] = sender_email
    message["To"] = email
    message["Subject"] = subject
    message.attach(MIMEText(body, "plain"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
        server.login(sender_email, password)
        server.sendmail(sender_email, email, message.as_string())

    return f"Email sent successfully to {email}"


# if __name__ == "__main__":
#     send_email(
#         "23pa1a0586@vishnu.edu.in",
#         "Test Subject",
#         "Test Body"
#     )

#     mcp.run(transport="streamable-http")

@mcp.tool
def send_email_tool(email: str, subject: str, body: str) -> str:
    """Send an email using the send_email function.
    
    Args:
        email (str): The recipient's email address.
        subject (str): The subject of the email.
        body (str): The body of the email.

    Returns:
        str: A message indicating the success or failure of the email sending.
    """
    return send_email(email, subject, body)


@mcp.tool
def draft_and_send_email_tool(
    emails: list[str], subject: str, instructions: str
) -> str:
    """Ask Gemini to draft an email body and send it to the listed recipients."""
    if not emails:
        raise ValueError("Provide at least one recipient email address.")
    if any(not email or "@" not in email for email in emails):
        raise ValueError("All recipient email addresses must be valid.")
    if not subject or not instructions:
        raise ValueError("A subject and drafting instructions are required.")

    body = draft_email(subject, instructions)
    results = [send_email(email, subject, body) for email in emails]
    return "\n".join(results)


mcp.run(transport="streamable-http")