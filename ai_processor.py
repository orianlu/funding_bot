# -*- coding: utf-8 -*-
"""
AI processing module - analyzes emails and linked content
"""
import json
import time
from openai import OpenAI

from config import OPENAI_API_KEY
from web_scraper import get_content_from_email, extract_urls_from_text

client = OpenAI(api_key=OPENAI_API_KEY)

# Map email senders to source names
SENDER_SOURCE_MAP = {
    "merkava": "מרכבה",
    "ifat": "איפא\"ת",
    "kakal": "קק\"ל",
    "kkl": "קק\"ל",
    "atlas": "אטלס",
}


def get_source_channel(sender_email):
    """
    Determine the source channel from sender email
    """
    sender_lower = sender_email.lower()
    for key, name in SENDER_SOURCE_MAP.items():
        if key in sender_lower:
            return f"מייל - {name}"
    return "מייל"


def analyze_email(email_data):
    """
    Analyze email and linked content to identify funding opportunities
    """
    sender = email_data.get('sender', '')
    subject = email_data.get('subject', '')
    body = email_data.get('body', '')

    # Get source channel
    source_channel = get_source_channel(sender)

    # Extract URLs and fetch content
    print(f"    Fetching linked content...")
    linked_content = get_content_from_email(body)

    # Build content for analysis
    extra_content = ""
    found_url = None

    for item in linked_content:
        if item.get('content'):
            extra_content += f"\n\n--- Content from {item['url'][:50]}... ---\n"
            extra_content += item['content'][:4000]
            if not found_url:
                found_url = item['url']

    # Also extract URLs that weren't fetched - prefer PDF links
    all_urls = extract_urls_from_text(body)
    pdf_urls = [u for u in all_urls if '.pdf' in u.lower()]
    if pdf_urls:
        found_url = pdf_urls[0]  # Prefer PDF
    elif all_urls and not found_url:
        found_url = all_urls[0]

    # Check if sender is Atlas - always treat as funding opportunity
    is_atlas = "atlas" in sender.lower()

    prompt = f"""
אתה מומחה בזיהוי קולות קוראים והזדמנויות למימון בישראל.

נתח את המייל והתוכן המקושר וזהה אם יש כאן קול קורא או הזדמנות למימון.
{"חשוב: מייל זה מגיע מאטלס - כל המיילים מאטלס הם קולות קוראים. התייחס אליו כקול קורא." if is_atlas else ""}

נושא המייל: {subject}
שולח: {sender}

תוכן המייל:
{body[:3000]}

{extra_content[:5000] if extra_content else ""}

=== כללי סינון חשובים ===
אל תכניס את הסוגים הבאים (החזר is_funding_opportunity: false):
- מכרז בפטור / התקשרות בפטור / פטור ממכרז
- הזדמנויות המיועדות רק לרשויות מקומיות
- קודי אימות, עדכונים כלליים, חדשות

אם זה קול קורא או הזדמנות מימון רלוונטית, החזר JSON בפורמט הבא:
{{
    "is_funding_opportunity": true,
    "source_name": "שם הקול קורא או המכרז - כותרת ברורה ומדויקת",
    "source_type": "מכרז / קול קורא / RFI - בחר את הסוג המתאים",
    "target_audience": "עסקים / עמותות - למי מיועדת ההזדמנות. אם מיועד לרשויות מקומיות בלבד, כתוב 'רשויות'",
    "description": "תאר בבירור: 1) מטרת התמיכה 2) נושאי התמיכה/המכרז 3) תנאי סף עיקריים. עד 500 תווים.",
    "eligibility_criteria": "רשום את כל תנאי הסף בפירוט עם מספור:\\n1. תנאי ראשון\\n2. תנאי שני\\nוכו'. אם לא נמצאו תנאי סף ברורים, כתוב 'לא זוהו תנאי סף'",
    "deadline": "תאריך סיום ההגשה בפורמט YYYY-MM-DD או null אם לא זוהה",
    "deadline_note": "אם לא זוהה תאריך, כתוב 'לא זוהה תאריך הגשה'",
    "notes": "הערות חשובות - סכומי מימון, דרישות מיוחדות, או null אם אין",
    "url": "העדף קישור ישיר לקובץ PDF. אם אין PDF, תן קישור לדף המידע. null אם לא נמצא"
}}

אם זה לא רלוונטי (פטור ממכרז, רשויות בלבד, עדכון כללי), החזר:
{{
    "is_funding_opportunity": false,
    "reason": "סיבה קצרה - למשל: פטור ממכרז / מיועד לרשויות / לא קול קורא"
}}

החזר רק את ה-JSON, ללא טקסט נוסף.
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "אתה עוזר שמנתח מיילים ומזהה קולות קוראים. החזר תמיד JSON תקין בלבד."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1
        )

        result_text = response.choices[0].message.content.strip()

        # Clean markdown if present
        if result_text.startswith("```"):
            result_text = result_text.split("```")[1]
            if result_text.startswith("json"):
                result_text = result_text[4:]

        result = json.loads(result_text)

        if result.get("is_funding_opportunity"):
            # Filter out if target audience is only local authorities
            target_audience = result.get("target_audience", "")
            if "רשויות" in target_audience and "עמותות" not in target_audience and "עסקים" not in target_audience:
                print(f"    [FILTER] Skipping - for local authorities only")
                return None

            return {
                "source_name": result.get("source_name", "לא צוין"),
                "source_channel": source_channel,
                "source_type": result.get("source_type", ""),
                "target_audience": target_audience,
                "description": result.get("description", ""),
                "eligibility_criteria": result.get("eligibility_criteria", ""),
                "deadline": result.get("deadline"),
                "deadline_note": result.get("deadline_note", ""),
                "notes": result.get("notes"),
                "url": result.get("url") or found_url,
                "email_id": email_data.get("id"),
                "email_subject": email_data.get("subject")
            }
        else:
            reason = result.get("reason", "")
            if reason:
                print(f"    [FILTER] {reason}")

        return None

    except json.JSONDecodeError as e:
        print(f"JSON parse error: {e}")
        return None
    except Exception as e:
        print(f"Error analyzing email: {e}")
        return None


def process_emails(emails):
    """
    Process list of emails and return funding opportunities
    """
    funding_opportunities = []

    for i, email in enumerate(emails):
        print(f"[{i+1}/{len(emails)}] {email.get('subject', 'No subject')[:50]}...")

        result = analyze_email(email)

        if result:
            print(f"  [OK] Found: {result['source_name'][:40]}")
            funding_opportunities.append(result)
        else:
            print(f"  [--] Not a funding opportunity")

        # Small delay to avoid rate limits
        time.sleep(1)

    return funding_opportunities
