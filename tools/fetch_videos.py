"""Find YouTube video candidates for the /videos/ page (Python 3.9+, stdlib only).

Run:  YOUTUBE_API_KEY=... python tools/fetch_videos.py

- Searches YouTube (Data API v3) with the queries in data/video-config.json, per blog topic.
- Adds the latest uploads of trusted channels (trusted_handles).
- Drops Shorts, very long videos, non-embeddable videos and anything matching the blocklist.
- Skips videos it has already proposed (data/video-candidates.json keeps them all).
- Writes data/video-report.md with a checklist when there are new candidates.
  The GitHub Action turns that file into an issue; ticking boxes and closing the issue approves them
  (see tools/approve_videos.py). Nothing goes on the site without approval.

Quota: a search costs 100 units, video details 1 unit per 50 videos. The free daily quota is 10,000 units.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CONFIG = json.loads((DATA / "video-config.json").read_text(encoding="utf-8-sig"))
CANDIDATES = DATA / "video-candidates.json"
APPROVED = DATA / "videos.json"
REPORT = DATA / "video-report.md"
KEY = os.environ.get("YOUTUBE_API_KEY", "").strip()
API = "https://www.googleapis.com/youtube/v3/"

if not KEY:
    print("YOUTUBE_API_KEY is not set; nothing to do.")
    sys.exit(0)


def api(method, **params):
    params["key"] = KEY
    url = API + method + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def seconds(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def blocked(text):
    text = text.lower()
    return any(word in text for word in CONFIG["blocklist"])


seen = json.loads(CANDIDATES.read_text(encoding="utf-8-sig")) if CANDIDATES.exists() else {}
approved = {v["id"] for v in json.loads(APPROVED.read_text(encoding="utf-8-sig"))} if APPROVED.exists() else set()
after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=CONFIG["published_within_days"])).strftime("%Y-%m-%dT%H:%M:%SZ")

found = {}  # video id -> topic
for topic, queries in CONFIG["queries"].items():
    for q in queries:
        res = api("search", part="snippet", q=q, type="video", maxResults=CONFIG["max_results_per_query"],
                  relevanceLanguage="en", safeSearch="strict", videoEmbeddable="true", publishedAfter=after)
        for item in res.get("items", []):
            found.setdefault(item["id"]["videoId"], topic)

for handle in CONFIG["trusted_handles"]:
    try:
        ch = api("channels", part="contentDetails", forHandle=handle).get("items", [])
    except Exception as e:  # a wrong handle should not stop the run
        print(f"skip {handle}: {e}")
        continue
    if not ch:
        print(f"skip {handle}: channel not found")
        continue
    uploads = ch[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    for item in api("playlistItems", part="contentDetails", playlistId=uploads, maxResults=5).get("items", []):
        found.setdefault(item["contentDetails"]["videoId"], "trusted")

new_ids = [v for v in found if v not in seen and v not in approved]
fresh = []
for i in range(0, len(new_ids), 50):
    batch = api("videos", part="snippet,contentDetails,status", id=",".join(new_ids[i:i + 50]))
    for v in batch.get("items", []):
        sn, cd = v["snippet"], v["contentDetails"]
        secs = seconds(cd.get("duration"))
        reason = None
        if not v.get("status", {}).get("embeddable", True):
            reason = "not embeddable"
        elif secs < CONFIG["min_seconds"] or secs > CONFIG["max_seconds"]:
            reason = f"length {secs}s"
        elif blocked(sn["title"] + " " + sn.get("description", "")):
            reason = "blocklist"
        elif sn["channelTitle"] in CONFIG.get("blocked_channels", []):
            reason = "blocked channel"
        elif not any(w in (sn["title"] + " " + sn.get("description", "")).lower() for w in CONFIG.get("require_any", [""])):
            reason = "off topic"
        elif sn.get("defaultAudioLanguage", "en")[:2] not in ("en", ""):
            reason = "language"
        seen[v["id"]] = {
            "id": v["id"], "topic": found[v["id"]], "title": sn["title"], "channel": sn["channelTitle"],
            "channel_id": sn["channelId"], "published": sn["publishedAt"][:10], "duration": cd.get("duration"),
            "seconds": secs, "thumbnail": f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg",
            "description": sn.get("description", "")[:300], "rejected": reason,
            "proposed": dt.date.today().isoformat(),
        }
        if not reason:
            fresh.append(seen[v["id"]])

DATA.mkdir(exist_ok=True)
CANDIDATES.write_text(json.dumps(seen, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

if fresh:
    lines = ["New YouTube videos found for the site. Tick the ones that fit, then close this issue.",
             "Ticked videos are added to /videos/ automatically. Unticked ones won't be proposed again.", ""]
    for topic in list(CONFIG["queries"]) + ["trusted"]:  # "trusted" = new uploads of trusted channels
        group = [c for c in fresh if c["topic"] == topic]
        if not group:
            continue
        lines.append(f"### {topic}")
        for c in group:
            mins = f"{c['seconds'] // 60}:{c['seconds'] % 60:02d}"
            lines.append(f"- [ ] <!--yt:{c['id']}|{topic}--> **{c['title']}** · {c['channel']} · {mins} · https://youtu.be/{c['id']}")
        lines.append("")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
elif REPORT.exists():
    REPORT.unlink()
print(f"{len(found)} found, {len(new_ids)} new, {len(fresh)} proposed")
