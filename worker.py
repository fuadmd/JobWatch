"""Cloud worker: reads every user's sources + interests from Firestore, fetches each URL once,
matches per user, saves matches to Firestore and sends Telegram alerts.
Runs on GitHub Actions (see .github/workflows/jobwatch.yml)."""
import hashlib
import ipaddress
import json
import os
from urllib.parse import urlparse

import autodetect
import matcher
import notifier

MAX_SOURCES = 20
MAX_ALERTS_PER_RUN = 10   # per user; the rest are still saved and visible on the site


def safe_url(u):
    """Users supply URLs, so refuse anything that is not a normal public http(s)/Telegram address."""
    if autodetect.telegram_channel(u):
        return True
    p = urlparse(u if "://" in u else "https://" + u)
    host = (p.hostname or "").lower()
    if p.scheme not in ("http", "https") or not host or host == "localhost" or host.endswith((".local", ".internal")):
        return False
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_global
    except ValueError:
        return True


GLOBAL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "global_sources.json")


def load_global():
    """Sources managed by the admin and shared by all users (global_sources.json)."""
    try:
        with open(GLOBAL_FILE, encoding="utf-8") as f:
            return [u for u in json.load(f) if isinstance(u, str)]
    except FileNotFoundError:
        return []


def fetch_any(u):
    """reliefweb:<country> = official API, email:inbox = alert emails (admin only); anything else = autodetect."""
    if u.startswith("reliefweb:"):
        import reliefweb
        return "api", reliefweb.fetch_jobs(u.split(":", 1)[1].strip() or "Syrian Arab Republic")
    if u == "email:inbox":
        import email_source
        return "email", email_source.fetch_jobs()
    return autodetect.fetch_jobs(u)


def job_key(job):
    return hashlib.sha1(matcher.normalize(job["title"])[:100].encode("utf-8")).hexdigest()


class FirestoreStore:
    def __init__(self):
        import firebase_admin
        from firebase_admin import credentials, firestore
        self._fs = firestore
        firebase_admin.initialize_app(credentials.Certificate(json.loads(os.environ["FIREBASE_SERVICE_ACCOUNT"])))
        self.db = firestore.client()

    def users(self):
        for d in self.db.collection("users").stream():
            x = d.to_dict() or {}
            x["uid"] = d.id
            yield x

    def has_match(self, uid, key):
        return self.db.collection("users").document(uid).collection("matches").document(key).get().exists

    def save_match(self, uid, key, data):
        self.db.collection("users").document(uid).collection("matches").document(key).set(
            {**data, "foundAt": self._fs.SERVER_TIMESTAMP})

    def set_initialized(self, uid):
        self.db.collection("users").document(uid).set({"initialized": True}, merge=True)


def user_sources(x, global_urls):
    own = [u for u in x.get("sources", [])[:MAX_SOURCES] if isinstance(u, str) and safe_url(u)]
    return own + [g for g in global_urls if g not in own]


def run(store, fetch=fetch_any, notify=notifier.notify, global_urls=None):
    global_urls = load_global() if global_urls is None else global_urls
    users = list(store.users())
    urls = sorted({u for x in users for u in user_sources(x, global_urls)})
    cache = {}
    for u in urls:                                   # every distinct URL is fetched once for all users
        try:
            cache[u] = fetch(u)[1]
            print(f"[source ok] {u}: {len(cache[u])} posts")
        except Exception as e:
            print(f"[source failed] {u}: {str(e)[:120]}")
    for x in users:
        uid = x["uid"]
        profile = {**x.get("profile", {}), "user_id": uid, "telegram_chat_id": x.get("telegram_chat_id", "")}
        silent = not x.get("initialized")            # a user's first run only fills the site, no alert flood
        seen, alerts = set(), 0
        for u in user_sources(x, global_urls):
            for job in cache.get(u, []):
                key = job_key(job)
                if key in seen:
                    continue
                seen.add(key)
                res = matcher.match(job, profile)
                if not res or store.has_match(uid, key):
                    continue
                score, reasons = res
                store.save_match(uid, key, {"title": job["title"], "url": job["url"], "source": job["source"],
                                            "score": score, "reasons": reasons})
                if not silent and alerts < MAX_ALERTS_PER_RUN:
                    notify(profile, job, score, reasons)
                    alerts += 1
        if silent:
            store.set_initialized(uid)
        print(f"[user {uid[:6]}] alerts sent: {alerts}")


if __name__ == "__main__":
    run(FirestoreStore())
