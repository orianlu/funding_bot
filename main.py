# -*- coding: utf-8 -*-
"""
Funding Bot - Email to Notion
"""
import sys
import io

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from gmail_client import get_gmail_service, get_emails_from_senders
from ai_processor import process_emails
from notion_handler import add_opportunities_to_notion


def main():
    print("=" * 50)
    print("Funding Bot - Kol Kore Scanner")
    print("=" * 50)

    # Step 1: Connect to Gmail
    print("\n[1] Connecting to Gmail...")
    try:
        gmail_service = get_gmail_service()
        print("  [OK] Connected to Gmail")
    except FileNotFoundError as e:
        print(f"  [ERROR] {e}")
        print("\nInstructions:")
        print("1. Go to https://console.cloud.google.com/")
        print("2. Create a new project")
        print("3. Enable Gmail API")
        print("4. Create OAuth 2.0 credentials")
        print("5. Download credentials.json to this folder")
        return
    except Exception as e:
        print(f"  [ERROR] Failed to connect to Gmail: {e}")
        return

    # Step 2: Read emails
    print("\n[2] Reading emails...")
    emails = get_emails_from_senders(gmail_service, max_results=20)
    print(f"  Found {len(emails)} emails")

    if not emails:
        print("  No emails to process")
        return

    # Step 3: Analyze with AI
    print("\n[3] Analyzing emails with AI...")
    opportunities = process_emails(emails)
    print(f"\n  Found {len(opportunities)} funding opportunities")

    if not opportunities:
        print("  No funding opportunities found")
        return

    # Step 4: Add to Notion
    print("\n[4] Adding to Notion...")
    added = add_opportunities_to_notion(opportunities)

    # Summary
    print("\n" + "=" * 50)
    print("Summary:")
    print(f"  Emails scanned: {len(emails)}")
    print(f"  Opportunities found: {len(opportunities)}")
    print(f"  Added to Notion: {added}")
    print("=" * 50)


if __name__ == "__main__":
    main()
