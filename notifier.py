"""Send alerts through a Telegram bot. Without token/chat_id it prints (dry run)."""
import html
import os
import time

import requests


def format_message(job, score, reasons):
    return (
        f"<b>{html.escape(job['title'])}</b>\n"
        f"المصدر: {html.escape(job['source'])}\n"
        f"التطابق: {int(score * 100)}%  |  {html.escape(' · '.join(reasons))}\n"
        f"{html.escape(job['url'])}"
    )


def notify(profile, job, score, reasons):
    msg = format_message(job, score, reasons)
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = profile.get("telegram_chat_id") or os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print(f"[dry-run → {profile['user_id']}]\n{msg}\n")
        return True
    r = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": False},
        timeout=20,
    )
    time.sleep(1.1)  # stay under Telegram's per-chat rate limit
    if not r.ok:
        print(f"Telegram error for {profile['user_id']}: {r.status_code} {r.text[:200]}")
    return r.ok
