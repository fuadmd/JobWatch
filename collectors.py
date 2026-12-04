"""Fetch job posts from RSS feeds, public Telegram channels (t.me/s/...) and plain HTML pages.
Every collector returns a list of dicts: source, title, text, url, published."""
import re
from urllib.parse import urljoin

import feedparser
import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobWatchPrototype/0.1)"}
TIMEOUT = 20


def _clean(html):
    return BeautifulSoup(html or "", "html.parser").get_text("\n").strip()


def _title_from(text, limit=120):
    for line in text.splitlines():
        if line.strip():
            return line.strip()[:limit]
    return ""


def parse_rss(source, content=None):
    feed = feedparser.parse(content if content is not None else source["url"])
    out = []
    for e in feed.entries:
        text = _clean(e.get("summary", ""))
        out.append({"source": source["name"], "title": e.get("title", "").strip(),
                    "text": text, "url": e.get("link", ""), "published": e.get("published", "")})
    return out


def parse_telegram(source, html):
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for msg in soup.select("div.tgme_widget_message"):
        body = msg.select_one(".tgme_widget_message_text")
        if not body:
            continue
        text = body.get_text("\n").strip()
        link = msg.select_one("a.tgme_widget_message_date")
        time_el = msg.select_one("time")
        out.append({"source": source["name"], "title": _title_from(text), "text": text,
                    "url": link["href"] if link else "",
                    "published": time_el.get("datetime", "") if time_el else ""})
    return out


def parse_html(source, html):
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for item in soup.select(source["item"]):
        t = item.select_one(source["title"])
        a = item.select_one(source["link"])
        if not t:
            continue
        href = urljoin(source["url"], a["href"]) if a and a.get("href") else ""
        out.append({"source": source["name"], "title": t.get_text(" ").strip(),
                    "text": item.get_text("\n").strip(), "url": href, "published": ""})
    return out


def collect(source):
    if "type" not in source:  # only a url was given: work out the source type automatically
        import autodetect
        return autodetect.fetch_jobs(source["url"])[1]
    kind = source["type"]
    if kind == "rss":
        return parse_rss(source)
    if kind == "telegram":
        r = requests.get(f"https://t.me/s/{source['channel']}", headers=HEADERS, timeout=TIMEOUT)
        r.raise_for_status()
        return parse_telegram(source, r.text)
    if kind == "html":
        r = requests.get(source["url"], headers=HEADERS, timeout=TIMEOUT)
        r.raise_for_status()
        return parse_html(source, r.text)
    raise ValueError(f"unknown source type: {kind}")
