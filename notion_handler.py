# -*- coding: utf-8 -*-
"""
Notion API connection and record management
"""
import re
from notion_client import Client

from config import NOTION_TOKEN, NOTION_DATABASE_ID


def is_valid_date(date_str):
    """Check if string is valid ISO date format YYYY-MM-DD"""
    if not date_str:
        return False
    pattern = r'^\d{4}-\d{2}-\d{2}$'
    return bool(re.match(pattern, date_str))

notion = Client(auth=NOTION_TOKEN)


def add_opportunity_to_notion(opportunity):
    """
    Add funding opportunity to Notion database
    """
    try:
        # Build properties
        properties = {
            "שם המקור": {
                "title": [
                    {
                        "text": {
                            "content": opportunity.get("source_name", "לא צוין")[:100]
                        }
                    }
                ]
            },
            "מי איתר?": {
                "select": {
                    "name": "funding_bot"
                }
            }
        }

        # מקור איתור (source channel - e.g., מייל - איפא"ת)
        if opportunity.get("source_channel"):
            properties["מקור איתור"] = {
                "multi_select": [
                    {"name": opportunity["source_channel"]}
                ]
            }

        # תחום מקור (source type - מכרז / קול קורא / RFI)
        if opportunity.get("source_type"):
            properties["תחום מקור"] = {
                "select": {
                    "name": opportunity["source_type"]
                }
            }

        # קהל היעד (target audience - עסקים / עמותות)
        if opportunity.get("target_audience"):
            properties["קהל היעד"] = {
                "select": {
                    "name": opportunity["target_audience"]
                }
            }

        # Deadline (תאריך סיום קול קורא)
        deadline = opportunity.get("deadline")
        if deadline and is_valid_date(deadline):
            properties["תאריך סיום קול קורא"] = {
                "date": {
                    "start": deadline
                }
            }

        # תאור הקול קורא (description)
        if opportunity.get("description"):
            properties["תאור הקול קורא"] = {
                "rich_text": [
                    {
                        "text": {
                            "content": opportunity["description"][:2000]
                        }
                    }
                ]
            }

        # ניתוח תנאי סף (eligibility criteria)
        if opportunity.get("eligibility_criteria"):
            properties["ניתוח תנאי סף"] = {
                "rich_text": [
                    {
                        "text": {
                            "content": opportunity["eligibility_criteria"][:2000]
                        }
                    }
                ]
            }

        # URL
        if opportunity.get("url"):
            properties["URL"] = {
                "url": opportunity["url"]
            }

        # Notes (הערות)
        notes_text = ""
        if opportunity.get("deadline_note"):
            notes_text += opportunity["deadline_note"]
        if opportunity.get("notes"):
            if notes_text:
                notes_text += "\n"
            notes_text += opportunity["notes"]

        if notes_text:
            properties["הערות"] = {
                "rich_text": [
                    {
                        "text": {
                            "content": notes_text[:2000]
                        }
                    }
                ]
            }

        # Create page
        response = notion.pages.create(
            parent={"database_id": NOTION_DATABASE_ID},
            properties=properties
        )

        print(f"  [OK] Added to Notion: {opportunity.get('source_name', '')[:40]}")
        return response

    except Exception as e:
        print(f"  [ERROR] Notion: {e}")
        return None


def check_if_exists(source_name):
    """
    Check if opportunity with same source_name already exists in Notion
    """
    try:
        # Truncate to match what's stored in Notion (100 chars)
        truncated_name = source_name[:100] if source_name else ""

        if not truncated_name:
            return False

        # Query database for matching source name (using contains for flexibility)
        response = notion.databases.query(
            database_id=NOTION_DATABASE_ID,
            filter={
                "property": "שם המקור",
                "title": {
                    "contains": truncated_name[:50]  # Use first 50 chars for matching
                }
            }
        )

        # Check if any result has a similar enough title
        if response.get("results"):
            for result in response["results"]:
                try:
                    existing_title = result["properties"]["שם המקור"]["title"][0]["text"]["content"]
                    # If titles match (after truncation), it's a duplicate
                    if existing_title == truncated_name:
                        return True
                except (KeyError, IndexError):
                    continue

        return False

    except Exception as e:
        print(f"  [WARN] Could not check duplicates: {e}")
        return False


def add_opportunities_to_notion(opportunities):
    """
    Add list of opportunities to Notion
    """
    added = 0
    skipped = 0

    for opp in opportunities:
        source_name = opp.get("source_name", "")[:100]  # Same truncation as stored
        if check_if_exists(source_name):
            print(f"  [SKIP] Already exists: {source_name[:40]}")
            skipped += 1
        else:
            result = add_opportunity_to_notion(opp)
            if result:
                added += 1

    if skipped > 0:
        print(f"\n  Skipped {skipped} duplicates")

    return added
