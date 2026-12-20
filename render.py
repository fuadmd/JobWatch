"""Browser rendering (method 5) for PUBLIC pages that build their content with JavaScript.
Never use it to get past logins, CAPTCHAs or access restrictions."""


def fetch_html(url, timeout_ms=30000):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(url, timeout=timeout_ms, wait_until="networkidle")
        html = page.content()
        browser.close()
        return html
