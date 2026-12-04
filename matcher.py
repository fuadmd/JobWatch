"""Rule-based matching of a job against a user profile (Arabic + English)."""
import re

_DIACRITICS = re.compile("[\u064B-\u0652\u0640]")
_ALEF = re.compile("[إأآٱ]")


def normalize(s):
    s = _DIACRITICS.sub("", (s or "").lower())
    s = _ALEF.sub("ا", s).replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"\s+", " ", s).strip()


def _has(term, haystack):
    t = normalize(term)
    if not t:
        return False
    if t.isascii():  # English: whole-word match so "MEAL" does not match "meaningful"
        return re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", haystack) is not None
    t = re.sub(r"^ال", "", t)  # so "الأمن" also matches "للأمن" / "بالأمن" / "والأمن"
    return t in haystack  # Arabic: substring match


def match(job, profile):
    """Return (score, reasons) if the job should be sent to this user, else None."""
    hay = normalize(job["title"] + "\n" + job["text"])
    enabled = profile.get("sources_enabled")
    if enabled is not None and job["source"] not in enabled:
        return None
    if any(_has(k, hay) for k in profile.get("exclude_keywords", [])):
        return None
    if any(_has(o, hay) for o in profile.get("organizations_exclude", [])):
        return None
    orgs = profile.get("organizations_include", [])
    if orgs and not any(_has(o, hay) for o in orgs):
        return None
    locs = profile.get("locations", [])
    loc_hits = [l for l in locs if _has(l, hay)]
    if locs and not loc_hits:
        return None
    kws = profile.get("keywords", [])
    hits = [k for k in kws if _has(k, hay)]
    if not hits:
        return None
    score = min(1.0, len(hits) / min(len(kws), 3))
    if score < profile.get("min_score", 0.3):
        return None
    reasons = [f"خبرات: {', '.join(hits)}"] + ([f"الموقع: {', '.join(loc_hits)}"] if loc_hits else [])
    return round(score, 2), reasons
