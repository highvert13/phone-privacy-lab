"""Find, check and queue YouTube videos for the /videos/ page (Python 3.9+, stdlib only).

Run:  YOUTUBE_API_KEY=... python tools/fetch_videos.py

Every candidate is checked against the rules in data/video-config.json:
- topic: title or description mentions at least one "require_any" word;
- no "blocklist" words, channel not in "blocked_channels";
- length between min_seconds and max_seconds, embeddable, English, not older than published_within_days;
- quality: at least selection.min_views views and selection.min_subscribers subscribers,
  unless the channel is in selection.trusted_channels.
Videos that pass get a score (views, channel size, like ratio, freshness, trusted bonus)
and go to data/video-queue.json. tools/publish_videos.py then publishes a few per day.
data/video-candidates.json remembers every video ever checked, so nothing is checked twice.

Quota: a search costs 100 units, video and channel details 1 unit per 50. Free quota: 10,000 units a day.
"""
import datetime as dt
import json
import math
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CONFIG = json.loads((DATA / "video-config.json").read_text(encoding="utf-8-sig"))
SEL = CONFIG["selection"]
CANDIDATES, QUEUE, APPROVED = DATA / "video-candidates.json", DATA / "video-queue.json", DATA / "videos.json"
KEY = os.environ.get("YOUTUBE_API_KEY", "").strip()
API = "https://www.googleapis.com/youtube/v3/"
TODAY = dt.datetime.now(dt.timezone.utc).date()

if not KEY:
    print("YOUTUBE_API_KEY is not set; nothing to do.")
    sys.exit(0)


def load(path, default):
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else default


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def api(method, **params):
    params["key"] = KEY
    with urllib.request.urlopen(API + method + "?" + urllib.parse.urlencode(params), timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def seconds(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


seen = load(CANDIDATES, {})
queue = load(QUEUE, [])
published = {v["id"] for v in load(APPROVED, [])}
queued = {q["id"] for q in queue}
after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=CONFIG["published_within_days"])).strftime("%Y-%m-%dT%H:%M:%SZ")

found = {}
for topic, queries in CONFIG["queries"].items():
    for q in queries:
        res = api("search", part="snippet", q=q, type="video", maxResults=CONFIG["max_results_per_query"],
                  relevanceLanguage="en", safeSearch="strict", videoEmbeddable="true", publishedAfter=after)
        for item in res.get("items", []):
            found.setdefault(item["id"]["videoId"], topic)

# re-check old candidates that were never scored (first run had no quality data)
new_ids = [v for v in found if v not in published and v not in queued and (v not in seen or "score" not in seen[v])]
details = {}
for i in range(0, len(new_ids), 50):
    for v in api("videos", part="snippet,contentDetails,status,statistics", id=",".join(new_ids[i:i + 50])).get("items", []):
        details[v["id"]] = v
channel_ids = sorted({v["snippet"]["channelId"] for v in details.values()})
subs = {}
for i in range(0, len(channel_ids), 50):
    for c in api("channels", part="statistics", id=",".join(channel_ids[i:i + 50])).get("items", []):
        st = c.get("statistics", {})
        subs[c["id"]] = 0 if st.get("hiddenSubscriberCount") else int(st.get("subscriberCount", 0))

added = 0
for vid, v in details.items():
    sn, cd, st = v["snippet"], v["contentDetails"], v.get("statistics", {})
    text = (sn["title"] + " " + sn.get("description", "")).lower()
    secs = seconds(cd.get("duration"))
    views, likes = int(st.get("viewCount", 0)), int(st.get("likeCount", 0))
    channel_subs = subs.get(sn["channelId"], 0)
    trusted = sn["channelTitle"] in SEL["trusted_channels"]
    reason = None
    if not v.get("status", {}).get("embeddable", True):
        reason = "not embeddable"
    elif secs < CONFIG["min_seconds"] or secs > CONFIG["max_seconds"]:
        reason = f"length {secs}s"
    elif any(w in text for w in CONFIG["blocklist"]):
        reason = "blocklist"
    elif sn["channelTitle"] in CONFIG.get("blocked_channels", []):
        reason = "blocked channel"
    elif not any(w in text for w in CONFIG["require_any"]):
        reason = "off topic"
    elif (sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "en")[:2] != "en":
        reason = "language"
    elif not trusted and views < SEL["min_views"]:
        reason = f"views {views}"
    elif not trusted and channel_subs < SEL["min_subscribers"]:
        reason = f"subscribers {channel_subs}"
    age_days = (TODAY - dt.date.fromisoformat(sn["publishedAt"][:10])).days
    quality = (math.log10(views + 1) + 0.5 * math.log10(channel_subs + 1) + min(20 * likes / views, 1.0)) if views else 0
    score = quality + (3 if trusted else 0) + (1 if age_days <= 365 else 0)
    entry = {
        "id": vid, "topic": found[vid], "title": sn["title"], "channel": sn["channelTitle"],
        "published": sn["publishedAt"][:10], "duration": cd.get("duration"), "seconds": secs,
        "views": views, "likes": likes, "subscribers": channel_subs, "score": round(score, 2),
        "description": sn.get("description", "")[:300], "rejected": reason, "checked": TODAY.isoformat(),
    }
    seen[vid] = entry
    if not reason:
        queue.append({k: entry[k] for k in ("id", "topic", "title", "channel", "published", "duration", "seconds", "description", "score")})
        added += 1

queue.sort(key=lambda q: (-q.get("priority", 0), -q.get("score", 0)))
DATA.mkdir(exist_ok=True)
save(CANDIDATES, seen)
save(QUEUE, queue)
rejected = sum(1 for vid in details if seen[vid]["rejected"])
print(f"{len(found)} found, {len(details)} checked, {rejected} rejected, {added} queued, {len(queue)} in queue")
