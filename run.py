"""JobWatch prototype: collect -> store -> match per user -> notify.

  python run.py --seed        # first run: store current posts WITHOUT sending alerts
  python run.py               # one cycle
  python run.py --loop 30     # repeat every 30 minutes
"""
import argparse
import glob
import json
import time

import collectors
import matcher
import notifier
import store


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def cycle(conn, sources, profiles, seed=False):
    new_jobs = []
    for src in sources:
        if not src.get("enabled", True):
            continue
        try:
            jobs = collectors.collect(src)
        except Exception as e:  # one broken source must not stop the others
            print(f"[source failed] {src['name']}: {e}")
            continue
        added = [j for j in jobs if store.add_job(conn, j)]
        print(f"[{src['name']}] fetched {len(jobs)}, new {len(added)}")
        new_jobs += added
    if seed:
        return
    for job in new_jobs:
        for profile in profiles:
            res = matcher.match(job, profile)
            if res and not store.was_sent(conn, profile["user_id"], job["id"]):
                score, reasons = res
                if notifier.notify(profile, job, score, reasons):
                    store.mark_sent(conn, profile["user_id"], job["id"], score)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", action="store_true")
    ap.add_argument("--loop", type=int, metavar="MINUTES")
    args = ap.parse_args()
    conn = store.connect()
    while True:
        sources = [{"url": s} if isinstance(s, str) else s for s in load_json("sources.json")]
        for s in sources:
            s.setdefault("name", s.get("url") or s.get("channel", "?"))
        profiles = [load_json(p) for p in glob.glob("profiles/*.json")]
        cycle(conn, sources, profiles, seed=args.seed)
        if not args.loop:
            break
        time.sleep(args.loop * 60)
