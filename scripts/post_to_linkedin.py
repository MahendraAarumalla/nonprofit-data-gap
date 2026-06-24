"""
post_to_linkedin.py — daily LinkedIn poster for The Nonprofit Data Gap.

Finds posts/dayX.json whose scheduled_date == today (America/Chicago) and
status == "pending", posts the body + image to LinkedIn, then adds the first
comment (link) on the post. Sets status="posted" on success, "failed" on error.

Safety / robustness:
  • Time gate: only posts when Chicago local time is 09:00–09:14 (so the workflow
    can fire every 15 min and this fires once, ~9am Central). Skipped for manual
    workflow_dispatch runs or --force.
  • Missing credentials → prints the full post + comment + image path and exits 0
    (manual-post fallback). Never crashes the run.
  • First comment is isolated: a comment failure still leaves the main post up.
  • --dry-run prints what would post and changes nothing.

Env / GitHub Secrets: LINKEDIN_ACCESS_TOKEN, LINKEDIN_PERSON_URN, GMAIL_APP_PASSWORD.
"""
import argparse
import json
import os
import smtplib
import subprocess
import sys
import time
import urllib.parse
from datetime import datetime
from email.mime.text import MIMEText
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
    CHI = ZoneInfo("America/Chicago")
except Exception:
    CHI = None

import requests

ROOT = Path(__file__).parent.parent
POSTS = ROOT / "posts"
LOG = ROOT / "logs" / "post_log.txt"

LI_TOKEN = os.environ.get("LINKEDIN_ACCESS_TOKEN", "")
LI_URN = os.environ.get("LINKEDIN_PERSON_URN", "")
GMAIL_USER = os.environ.get("GMAIL_USER", "mahendragudipadu@gmail.com")
GMAIL_PW = os.environ.get("GMAIL_APP_PASSWORD", "")
NOTIFY = os.environ.get("NOTIFY_EMAIL", "mahendragudipadu@gmail.com")


def log(msg):
    LOG.parent.mkdir(exist_ok=True)
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}] {msg}"
    print(line, flush=True)
    with LOG.open("a") as f:
        f.write(line + "\n")


def chicago_now():
    return datetime.now(CHI) if CHI else datetime.utcnow()


def todays_post():
    today = os.environ.get("NDG_TODAY") or chicago_now().date().isoformat()
    for fp in sorted(POSTS.glob("day*.json")):
        d = json.loads(fp.read_text())
        if d.get("scheduled_date") == today and d.get("status") == "pending":
            return fp, d
    return None, None


# ── LinkedIn API ──────────────────────────────────────────────────────────────
def _headers():
    return {"Authorization": f"Bearer {LI_TOKEN}", "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0"}


def upload_image(image_bytes):
    reg = requests.post(
        "https://api.linkedin.com/v2/assets?action=registerUpload",
        headers=_headers(),
        json={"registerUploadRequest": {
            "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
            "owner": LI_URN,
            "serviceRelationships": [{"relationshipType": "OWNER",
                                      "identifier": "urn:li:userGeneratedContent"}]}})
    reg.raise_for_status()
    v = reg.json()["value"]
    url = v["uploadMechanism"]["com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"]["uploadUrl"]
    asset = v["asset"]
    put = requests.put(url, headers={"Authorization": f"Bearer {LI_TOKEN}"}, data=image_bytes)
    put.raise_for_status()
    log(f"image uploaded → {asset}")
    return asset


def create_post(d, asset):
    resp = requests.post(
        "https://api.linkedin.com/v2/ugcPosts", headers=_headers(),
        json={"author": LI_URN, "lifecycleState": "PUBLISHED",
              "specificContent": {"com.linkedin.ugc.ShareContent": {
                  "shareCommentary": {"text": d["post_text"]},
                  "shareMediaCategory": "IMAGE",
                  "media": [{"status": "READY", "media": asset,
                             "title": {"text": d.get("title", f"Day {d['day']}")}}]}},
              "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"}})
    resp.raise_for_status()
    urn = resp.json().get("id", "")
    log(f"post published → {urn}")
    return urn


def add_comment(urn, text):
    enc = urllib.parse.quote(urn, safe="")
    try:
        r = requests.post(f"https://api.linkedin.com/v2/socialActions/{enc}/comments",
                          headers=_headers(),
                          json={"actor": LI_URN, "message": {"text": text}})
        log("first comment posted" if r.ok else f"comment failed: {r.status_code} {r.text[:200]}")
    except Exception as e:
        log(f"comment failed (non-fatal): {e}")


def notify(d, urn):
    if not GMAIL_PW:
        log("no GMAIL_APP_PASSWORD — skipping email")
        return
    day = d["day"]
    body = (f"Day {day} of 10 is live on LinkedIn — The Nonprofit Data Gap.\n\n"
            f"Finding: {d.get('verified_number','')}\n"
            f"Dashboard: https://mahendraaarumalla.github.io/nonprofit-data-gap/day{day}/\n"
            f"Post: https://www.linkedin.com/feed/update/{urn}/\n\n"
            + (f"Next: Day {day+1} next weekday at 9am Central.\n" if day < 10
               else "That's all 10 days. Challenge complete.\n"))
    msg = MIMEText(body)
    msg["Subject"] = f"✅ Day {day} posted — The Nonprofit Data Gap"
    msg["From"], msg["To"] = GMAIL_USER, NOTIFY
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
            s.login(GMAIL_USER, GMAIL_PW)
            s.send_message(msg)
        log(f"email sent to {NOTIFY}")
    except Exception as e:
        log(f"email failed (non-fatal): {e}")


def mark(fp, d, status):
    d["status"] = status
    fp.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
    for cmd in (["git", "config", "user.email", "action@github.com"],
                ["git", "config", "user.name", "LinkedIn Bot"],
                ["git", "add", str(fp), str(LOG)],
                ["git", "commit", "-m", f"Day {d['day']} {status} [skip ci]"],
                ["git", "push"]):
        subprocess.run(cmd, check=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="ignore the 9am Chicago time gate")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    now = chicago_now()
    log(f"=== run — Chicago {now:%Y-%m-%d %H:%M} ===")
    fp, d = todays_post()
    if not d:
        log("no pending post scheduled for today.")
        sys.exit(0)

    manual = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch" or a.force or a.dry_run
    if not manual and not (now.hour == 9 and now.minute < 15):
        log(f"not the 9am Central window (now {now:%H:%M}); skipping.")
        sys.exit(0)

    img = ROOT / d.get("image_path", "")
    if not d.get("post_text") or not img.exists():
        log(f"Day {d['day']} not ready (post_text empty or image missing: {d.get('image_path')}). "
            f"Skipping safely.")
        sys.exit(0)

    if a.dry_run or not (LI_TOKEN and LI_URN):
        reason = "DRY RUN" if a.dry_run else "no LinkedIn credentials — manual-post fallback"
        log(f"{reason}: printing Day {d['day']} for manual posting.")
        print("\n" + "=" * 70 + f"\nDAY {d['day']} — POST BODY:\n" + "=" * 70)
        print(d["post_text"])
        print("\n--- FIRST COMMENT ---\n" + d.get("first_comment", ""))
        print("\n--- IMAGE ---\n" + str(img))
        sys.exit(0)

    try:
        asset = upload_image(img.read_bytes())
        urn = create_post(d, asset)
        time.sleep(30)
        add_comment(urn, d.get("first_comment", ""))
        mark(fp, d, "posted")
        notify(d, urn)
        log(f"Day {d['day']} complete. ✓")
    except Exception as e:
        log(f"ERROR Day {d['day']}: {e}")
        mark(fp, d, "failed")
        raise


if __name__ == "__main__":
    main()
