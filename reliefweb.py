"""Official ReliefWeb API (method 6). Needs an approved appname in env RELIEFWEB_APPNAME."""
import os

import requests
from bs4 import BeautifulSoup

API = "https://api.reliefweb.int/v2/jobs"


def parse(data, source="reliefweb.int"):
    out = []
    for item in data.get("data", []):
        f = item.get("fields", {})
        sources = ", ".join(s.get("name", "") for s in f.get("source", []) if isinstance(s, dict))
        places = ", ".join(x.get("name", "") for x in f.get("country", []) + f.get("city", []) if isinstance(x, dict))
        body = BeautifulSoup(f.get("body", "") or "", "html.parser").get_text("\n").strip()
        out.append({"source": source, "title": f.get("title", "").strip(),
                    "text": "\n".join(x for x in (sources, places, body[:700]) if x),
                    "url": f.get("url") or f.get("url_alias") or item.get("href", ""),
                    "published": (f.get("date") or {}).get("created", "")})
    return out


def fetch_jobs(country="Syrian Arab Republic", limit=50):
    appname = os.environ.get("RELIEFWEB_APPNAME")
    if not appname:
        raise RuntimeError("RELIEFWEB_APPNAME secret is not set")
    body = {"limit": limit, "preset": "latest",
            "fields": {"include": ["title", "url", "body", "source.name", "country.name", "city.name", "date.created"]},
            "filter": {"field": "country.name", "value": country}}
    r = requests.post(API, params={"appname": appname}, json=body, timeout=30)
    r.raise_for_status()
    return parse(r.json())
