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


def run(store, fetch=autodetect.fetch_jobs, notify=notifier.notify):
    users = list(store.users())
    urls = sorted({u for x in users for u in x.get("sources", [])[:MAX_SOURCES] if isinstance(u, str) and safe_url(u)})
    cache = {}
    for u in urls:                                   # every distinct URL is fetched once for all users
        try:
            cache[u] = fetch(u)
            print(f"[source ok] {u}: {len(cache[u])} posts")
        except Exception as e:
            print(f"[source failed] {u}: {str(e)[:120]}")
    for x in users:
        uid = x["uid"]
        profile = {**x.get("profile", {}), "user_id": uid, "telegram_chat_id": x.get("telegram_chat_id", "")}
        silent = not x.get("initialized")            # a user's first run only fills the site, no alert flood
        seen, alerts = set(), 0
        for u in x.get("sources", [])[:MAX_SOURCES]:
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
