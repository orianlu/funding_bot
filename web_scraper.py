# -*- coding: utf-8 -*-
"""
Web scraping module - fetches content from URLs and PDFs
Uses Selenium with Chrome profile for authenticated sites
"""
import re
import io
import os
import time
import requests
from bs4 import BeautifulSoup
from PyPDF2 import PdfReader
from urllib.parse import urljoin, urlparse

# Domains that require authentication - disabled (Chrome debugging issues)
# To enable: start Chrome with start_chrome_debug.bat first
AUTH_DOMAINS = []

# Chrome profile path
CHROME_PROFILE_PATH = os.path.expanduser('~') + r'\AppData\Local\Google\Chrome\User Data'


def extract_urls_from_text(text):
    """
    Extract all URLs from text
    """
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
    urls = re.findall(url_pattern, text)
    # Clean URLs - remove trailing punctuation
    cleaned_urls = []
    for url in urls:
        url = url.rstrip('.,;:!?)')
        if url and len(url) > 10:
            cleaned_urls.append(url)
    return list(set(cleaned_urls))


def needs_authentication(url):
    """
    Check if URL requires authentication
    """
    domain = urlparse(url).netloc.lower()
    for auth_domain in AUTH_DOMAINS:
        if auth_domain in domain:
            return True
    return False


def fetch_with_selenium(url, timeout=30):
    """
    Fetch content using Selenium - connects to existing Chrome with Remote Debugging
    """
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options

        print(f"    Connecting to Chrome...")

        options = Options()
        # Connect to existing Chrome instance with remote debugging
        options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")

        driver = webdriver.Chrome(options=options)

        try:
            driver.set_page_load_timeout(timeout)
            driver.get(url)

            # Wait for page to load
            time.sleep(3)

            # Get page content
            html = driver.page_source
            final_url = driver.current_url

            return extract_html_content(html, final_url), final_url

        finally:
            driver.quit()

    except Exception as e:
        print(f"    Selenium error: {e}")
        return None, url


def fetch_url_content(url, timeout=15):
    """
    Fetch content from a URL - handles both web pages and PDFs
    Uses Selenium for authenticated sites
    """
    # Check if this URL needs authentication
    if needs_authentication(url):
        return fetch_with_selenium(url)

    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
        response.raise_for_status()

        content_type = response.headers.get('Content-Type', '').lower()

        # Handle PDF
        if 'pdf' in content_type or url.lower().endswith('.pdf'):
            return extract_pdf_content(response.content), url

        # Handle HTML
        if 'html' in content_type or 'text' in content_type:
            return extract_html_content(response.text, url), url

        return None, url

    except Exception as e:
        print(f"    Error fetching {url[:50]}...: {e}")
        return None, url


def extract_html_content(html, base_url):
    """
    Extract text content from HTML
    """
    try:
        soup = BeautifulSoup(html, 'html.parser')

        # Remove script and style elements
        for element in soup(['script', 'style', 'nav', 'footer', 'header']):
            element.decompose()

        # Get text
        text = soup.get_text(separator='\n', strip=True)

        # Clean up whitespace
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        text = '\n'.join(lines)

        # Limit length
        if len(text) > 8000:
            text = text[:8000] + "..."

        return text

    except Exception as e:
        print(f"    Error parsing HTML: {e}")
        return None


def extract_pdf_content(pdf_bytes):
    """
    Extract text content from PDF
    """
    try:
        pdf_file = io.BytesIO(pdf_bytes)
        reader = PdfReader(pdf_file)

        text_parts = []
        for page in reader.pages[:10]:  # Limit to first 10 pages
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)

        text = '\n'.join(text_parts)

        # Limit length
        if len(text) > 8000:
            text = text[:8000] + "..."

        return text

    except Exception as e:
        print(f"    Error reading PDF: {e}")
        return None


def get_content_from_email(email_body):
    """
    Extract URLs from email and fetch their content
    Returns: list of (url, content) tuples
    """
    urls = extract_urls_from_text(email_body)
    results = []

    for url in urls[:3]:  # Limit to 3 URLs per email
        content, final_url = fetch_url_content(url)
        if content:
            results.append({
                'url': final_url,
                'content': content
            })

    return results
