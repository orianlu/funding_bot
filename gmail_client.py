"""
חיבור ל-Gmail API וקריאת מיילים
"""
import os
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from config import GMAIL_SCOPES, EMAIL_SENDERS


def get_gmail_service():
    """מתחבר ל-Gmail API ומחזיר את השירות"""
    creds = None

    # בדיקה אם יש טוקן שמור
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", GMAIL_SCOPES)

    # אם אין credentials תקינים, מבצע אימות
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists("credentials.json"):
                raise FileNotFoundError(
                    "חסר קובץ credentials.json!\n"
                    "יש להוריד אותו מ-Google Cloud Console"
                )
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", GMAIL_SCOPES)
            creds = flow.run_local_server(port=0)

        # שמירת הטוקן לשימוש עתידי
        with open("token.json", "w") as token:
            token.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def get_emails_from_senders(service, max_results=50):
    """
    מביא מיילים מהשולחים ברשימה
    """
    emails = []

    # בניית שאילתת חיפוש
    sender_query = " OR ".join([f"from:{sender}" for sender in EMAIL_SENDERS if sender])

    if not sender_query:
        print("אין שולחים מוגדרים ב-EMAIL_SENDERS")
        return emails

    try:
        # חיפוש מיילים
        results = service.users().messages().list(
            userId="me",
            q=sender_query,
            maxResults=max_results
        ).execute()

        messages = results.get("messages", [])

        for msg in messages:
            email_data = get_email_content(service, msg["id"])
            if email_data:
                emails.append(email_data)

    except Exception as e:
        print(f"שגיאה בקריאת מיילים: {e}")

    return emails


def get_email_content(service, msg_id):
    """
    מביא את תוכן המייל לפי ID
    """
    try:
        message = service.users().messages().get(
            userId="me",
            id=msg_id,
            format="full"
        ).execute()

        headers = message.get("payload", {}).get("headers", [])

        # חילוץ פרטי המייל
        subject = ""
        sender = ""
        date = ""

        for header in headers:
            name = header.get("name", "").lower()
            if name == "subject":
                subject = header.get("value", "")
            elif name == "from":
                sender = header.get("value", "")
            elif name == "date":
                date = header.get("value", "")

        # חילוץ תוכן המייל
        body = extract_body(message.get("payload", {}))

        return {
            "id": msg_id,
            "subject": subject,
            "sender": sender,
            "date": date,
            "body": body
        }

    except Exception as e:
        print(f"שגיאה בקריאת מייל {msg_id}: {e}")
        return None


def extract_body(payload):
    """
    מחלץ את תוכן הטקסט מהמייל
    """
    body = ""

    if "body" in payload and payload["body"].get("data"):
        body = base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8")

    elif "parts" in payload:
        for part in payload["parts"]:
            if part.get("mimeType") == "text/plain":
                if part.get("body", {}).get("data"):
                    body = base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8")
                    break
            elif part.get("mimeType") == "text/html":
                if part.get("body", {}).get("data"):
                    body = base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8")
            elif "parts" in part:
                body = extract_body(part)
                if body:
                    break

    return body
