#!/usr/bin/env python3
"""Post approved Shorts from youtube/queue.json to YouTube (YouTube Data API v3).

Standard library only. Secrets come from environment variables:
  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN

A queue entry is posted only when ALL of these are true:
  - "approved" is true
  - "post_on" (YYYY-MM-DD, India time) is today or earlier
  - it is not already listed in youtube/posted.json
Privacy defaults to "private". "public" is used only if the entry says so.
"""
import json, os, sys, time, datetime, urllib.request, urllib.parse, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
QUEUE = os.path.join(HERE, "queue.json")
POSTED = os.path.join(HERE, "posted.json")
TOKEN_URL = os.environ.get("YT_TOKEN_URL", "https://oauth2.googleapis.com/token")
UPLOAD_URL = os.environ.get("YT_UPLOAD_URL", "https://www.googleapis.com/upload/youtube/v3/videos")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def load(path, default):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def check_entry(e):
    errs = []
    for k in ("id", "file", "title", "description", "post_on"):
        if not e.get(k):
            errs.append("missing " + k)
    if e.get("title") and len(e["title"]) > 100:
        errs.append("title longer than 100 characters")
    if e.get("description") and len(e["description"]) > 5000:
        errs.append("description longer than 5000 characters")
    tags = e.get("tags") or []
    if sum(len(t) + 1 for t in tags) > 480:
        errs.append("tags too long (limit is about 500 characters in total)")
    if e.get("privacy", "private") not in ("private", "unlisted", "public"):
        errs.append("privacy must be private, unlisted or public")
    if e.get("file") and not os.path.exists(os.path.join(HERE, e["file"])):
        errs.append("video file not found: " + e["file"])
    elif e.get("file") and os.path.getsize(os.path.join(HERE, e["file"])) > 256 * 1024 * 1024:
        errs.append("video file larger than 256 MB")
    try:
        datetime.date.fromisoformat(e.get("post_on", ""))
    except ValueError:
        errs.append("post_on must look like 2026-12-19")
    return errs


def access_token():
    data = urllib.parse.urlencode({
        "client_id": os.environ["YT_CLIENT_ID"],
        "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }).encode()
    with urllib.request.urlopen(urllib.request.Request(TOKEN_URL, data=data), timeout=60) as r:
        return json.load(r)["access_token"]


def upload(e, token):
    path = os.path.join(HERE, e["file"])
    size = os.path.getsize(path)
    body = {
        "snippet": {
            "title": e["title"],
            "description": e["description"],
            "tags": e.get("tags") or [],
            "categoryId": str(e.get("category_id", "24")),  # 24 = Entertainment; 22 People & Blogs, 10 Music
        },
        "status": {
            "privacyStatus": e.get("privacy", "private"),
            "selfDeclaredMadeForKids": False,
            "embeddable": True,
        },
    }
    if e.get("publish_at"):  # only valid together with privacy "private"
        body["status"]["privacyStatus"] = "private"
        body["status"]["publishAt"] = e["publish_at"]
    init = urllib.request.Request(
        UPLOAD_URL + "?uploadType=resumable&part=snippet,status",
        data=json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(size),
            "X-Upload-Content-Type": "video/mp4",
        },
        method="POST",
    )
    with urllib.request.urlopen(init, timeout=60) as r:
        session = r.headers["Location"]
    with open(path, "rb") as f:
        payload = f.read()
    last = None
    for attempt in range(4):
        try:
            put = urllib.request.Request(session, data=payload, method="PUT", headers={
                "Content-Length": str(size), "Content-Type": "video/mp4"})
            with urllib.request.urlopen(put, timeout=600) as r:
                return json.load(r)
        except urllib.error.HTTPError as err:
            if err.code < 500:
                raise
            last = err
        except urllib.error.URLError as err:
            last = err
        time.sleep(5 * (attempt + 1))
    raise RuntimeError("upload failed after retries: %s" % last)


def main():
    dry = "--dry-run" in sys.argv
    queue = load(QUEUE, [])
    posted = load(POSTED, [])
    done = {p["id"] for p in posted}
    today = datetime.datetime.now(IST).date()
    bad = False
    due = []
    for e in queue:
        errs = [] if e.get("id") in done else check_entry(e)
        state = "posted" if e.get("id") in done else ("not approved" if not e.get("approved") else "approved")
        if errs:
            print("PROBLEM in %s: %s" % (e.get("id", "?"), "; ".join(errs)))
            if e.get("approved") and e.get("id") not in done:
                bad = True
            continue
        when = datetime.date.fromisoformat(e["post_on"])
        print("%-28s %-12s post_on %s  privacy %s" % (e["id"], state, e["post_on"], e.get("privacy", "private")))
        if state == "approved" and when <= today:
            due.append(e)
    if bad:
        print("An approved entry has a problem; fix it first.")
        return 1
    if not due:
        print("Nothing approved and due today. No upload.")
        return 0
    if dry:
        print("DRY RUN. Would upload: " + ", ".join(e["id"] for e in due))
        return 0
    token = access_token()
    for e in due[:1]:  # at most one video per run
        res = upload(e, token)
        vid = res["id"]
        print("UPLOADED %s -> https://youtu.be/%s (%s)" % (e["id"], vid, res.get("status", {}).get("privacyStatus")))
        posted.append({"id": e["id"], "video_id": vid, "url": "https://youtu.be/" + vid,
                       "posted_at": datetime.datetime.now(IST).isoformat(timespec="seconds"),
                       "privacy": res.get("status", {}).get("privacyStatus")})
        save(POSTED, posted)
        # the video file is only needed for the upload; the workflow removes it from the repo afterwards
    return 0


if __name__ == "__main__":
    sys.exit(main())
