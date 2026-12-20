"""Email alerts (method 3): read job-alert emails from a dedicated inbox over IMAP.
Env: IMAP_USER, IMAP_PASSWORD (Gmail: an App Password), IMAP_HOST (default imap.gmail.com),
     EMAIL_ALLOW = comma-separated sender addresses/domains that may feed the app.
Email is untrusted input: only link texts and URLs are extracted, never instructions."""
import email
import imaplib
import os
import re
from email.header import decode_header, make_header

from bs4 import BeautifulSoup

SKIP = re.compile(r"unsubscribe|manage (your )?(alerts|preferences|subscription)|preferences|privacy|view (this )?in (your )?browser|إلغاء الاشتراك|تفضيلات", re.I)


def parse_email(raw):
    msg = email.message_from_bytes(raw)
    sender = str(make_header(decode_header(msg.get("From", ""))))
    html = None
    for part in msg.walk():
        if part.get_content_type() == "text/html":
            html = part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", "replace")
    jobs, seen = [], set()
    if html:
        soup = BeautifulSoup(html, "html.parser")
        m = re.search(r"@([\w.-]+)", sender)
        src = "email: " + (m.group(1) if m else sender[:40])
        for a in soup.find_all("a", href=True):
            t, h = a.get_text(" ", strip=True), a["href"]
            if not h.startswith("http") or h in seen or not (12 <= len(t) <= 200) or SKIP.search(t + " " + h):
                continue
            seen.add(h)
            block = a.find_parent(["tr", "li", "div", "p"]) or a
            jobs.append({"source": src, "title": t, "text": block.get_text("\n", strip=True)[:600],
                         "url": h, "published": msg.get("Date", "")})
    return sender, jobs


def fetch_jobs(max_msgs=50):
    allow = [a.strip().lower() for a in os.environ.get("EMAIL_ALLOW", "").split(",") if a.strip()]
    if not allow:
        raise RuntimeError("EMAIL_ALLOW is not set (list the sender domains you trust)")
    M = imaplib.IMAP4_SSL(os.environ.get("IMAP_HOST", "imap.gmail.com"))
    M.login(os.environ["IMAP_USER"], os.environ["IMAP_PASSWORD"])
    M.select("INBOX")
    _, data = M.search(None, "UNSEEN")
    out = []
    for num in data[0].split()[-max_msgs:]:
        _, parts = M.fetch(num, "(RFC822)")
        sender, jobs = parse_email(parts[0][1])
        if any(a in sender.lower() for a in allow):
            out += jobs
            M.store(num, "+FLAGS", "\\Seen")   # processed; the next run only sees new emails
    M.logout()
    return out
