"""SQLite storage: jobs (shared by all users) and sent notifications (per user)."""
import hashlib
import sqlite3
from datetime import datetime, timezone

from matcher import normalize

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(
  id TEXT PRIMARY KEY, fp TEXT, source TEXT, title TEXT, text TEXT,
  url TEXT, published TEXT, fetched TEXT);
CREATE INDEX IF NOT EXISTS jobs_fp ON jobs(fp);
CREATE TABLE IF NOT EXISTS sent(
  user_id TEXT, job_id TEXT, score REAL, at TEXT,
  PRIMARY KEY(user_id, job_id));
"""


def connect(path="jobwatch.db"):
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


def _h(s):
    return hashlib.sha1(s.encode("utf-8")).hexdigest()


def add_job(conn, job):
    """Insert a job. Returns True if it is new (not seen by URL or by content)."""
    job_id = _h(job["url"] or job["title"] + job["text"][:200])
    fp = _h(normalize(job["title"])[:100])  # catches the same ad posted on several sources
    if conn.execute("SELECT 1 FROM jobs WHERE id=? OR fp=?", (job_id, fp)).fetchone():
        return False
    job["id"] = job_id
    conn.execute(
        "INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?)",
        (job_id, fp, job["source"], job["title"], job["text"], job["url"],
         job.get("published", ""), datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    return True


def was_sent(conn, user_id, job_id):
    return conn.execute("SELECT 1 FROM sent WHERE user_id=? AND job_id=?", (user_id, job_id)).fetchone() is not None


def mark_sent(conn, user_id, job_id, score):
    conn.execute("INSERT OR IGNORE INTO sent VALUES(?,?,?,?)",
                 (user_id, job_id, score, datetime.now(timezone.utc).isoformat()))
    conn.commit()
