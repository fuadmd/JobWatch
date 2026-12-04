"""URLs + profile -> matched jobs (used by the local web app)."""
import autodetect
import matcher


def search(urls, profile):
    seen, sources, jobs = set(), [], []
    for u in urls:
        try:
            kind, posts = autodetect.fetch_jobs(u)
        except Exception as e:
            sources.append({"url": u, "error": str(e)[:160]})
            continue
        n = 0
        for p in posts:
            fp = matcher.normalize(p["title"])[:100]
            if fp in seen:
                continue
            seen.add(fp)
            res = matcher.match(p, profile)
            if res:
                jobs.append({**p, "score": res[0], "reasons": res[1]})
                n += 1
        sources.append({"url": u, "kind": kind, "fetched": len(posts), "matched": n})
    jobs.sort(key=lambda j: -j["score"])
    return {"sources": sources, "jobs": jobs}
