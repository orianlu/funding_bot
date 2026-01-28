"""
הגדרות המערכת
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Notion
NOTION_TOKEN = os.getenv("NOTION_TOKEN")
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID")

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Gmail
EMAIL_SENDERS = os.getenv("EMAIL_SENDERS", "").split(",")

# Gmail API Scopes
GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
