"""Give it ANY url; it works out what kind of source it is and returns job posts.
  t.me/channel  -> public Telegram channel      page with RSS/Atom  -> feed
  RSS/Atom url  -> feed                         anything else       -> generic link extraction"""
import os
import re
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from collectors import HEADERS, TIMEOUT, parse_rss, parse_telegram

JOBISH = re.compile(r"job|career|vacanc|position|opening|apply|hiring|recruit|tender|وظيف|فرص|شاغر|مطلوب|توظيف|تعيين", re.I)
SKIP_TEXT = re.compile(r"^(home|about|contact|login|sign|register|next|previous|more|read more|الرئيسية|اتصل|تسجيل|المزيد|التالي|السابق)", re.I)


def _get(url):
    r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    r.raise_for_status()
    return r


def telegram_channel(url):
    m = re.match(r"^\s*(?:https?://)?(?:t\.me|telegram\.me)/(?:s/)?([A-Za-z0-9_]{4,})", url) or \
        re.match(r"^\s*@([A-Za-z0-9_]{4,})\s*$", url)
    return m.group(1) if m else None


def generic_html(src, soup):
    """No feed available: collect links that look like individual job/announcement entries."""
    for t in soup(["script", "style", "nav", "header", "footer", "aside"]):
        t.decompose()
    out = {}
    for a in soup.find_all("a", href=True):
        text = a.get_text(" ", strip=True)
        href = urljoin(src["url"], a["href"])
        if not href.startswith("http") or href in out:
            continue
        if not (12 <= len(text) <= 200) or SKIP_TEXT.match(text):
            continue
        if not JOBISH.search(href + " " + text) and len(text.split()) < 3:
            continue
        block = a.find_parent(["li", "article", "tr", "div"]) or a
        out[href] = {"source": src["name"], "title": text,
                     "text": block.get_text("\n", strip=True)[:800], "url": href, "published": ""}
    return list(out.values())


def fetch_jobs(url):
    """Returns (kind, [job dicts]). Raises on network errors."""
    url = url.strip()
    ch = telegram_channel(url)
    if ch:
        return "telegram", parse_telegram({"name": "@" + ch}, _get(f"https://t.me/s/{ch}").text)
    if not url.startswith("http"):
        url = "https://" + url
    r = _get(url)
    src = {"name": urlparse(url).netloc, "url": url}
    head = r.text.lstrip()[:300].lower()
    if "xml" in r.headers.get("content-type", "").lower() or head.startswith("<?xml") or "<rss" in head or "<feed" in head:
        return "rss", parse_rss(src, r.content)
    soup = BeautifulSoup(r.text, "html.parser")
    for l in soup.find_all("link", rel="alternate"):
        t = (l.get("type") or "").lower()
        if ("rss" in t or "atom" in t) and l.get("href"):
            jobs = parse_rss(src, _get(urljoin(url, l["href"])).content)
            if jobs:
                return "rss", jobs
    jobs = generic_html(src, soup)
    if not jobs and os.environ.get("USE_BROWSER") == "1":   # JS-built page: render it in a real browser
        import render
        jobs = generic_html(src, BeautifulSoup(render.fetch_html(url), "html.parser"))
    return "html", jobs
