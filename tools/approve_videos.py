"""Add the videos ticked in a review issue to data/videos.json (Python 3.9+, stdlib only).

Run by the GitHub Action when a "videos" issue is closed:
    ISSUE_BODY="..." python tools/approve_videos.py

A ticked line looks like:  - [x] <!--yt:VIDEO_ID|topic--> **Title** ...
Details come from data/video-candidates.json. To add a short comment from Daniel,
fill the "note" field of the video in data/videos.json (1 to 3 sentences, friendly tone).
"""
import datetime as dt
import json
import os
import re
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
body = os.environ.get("ISSUE_BODY", "")
ticked = re.findall(r"-\s*\[[xX]\]\s*<!--yt:([A-Za-z0-9_-]{11})\|([a-z-]+)-->", body)

candidates = json.loads((DATA / "video-candidates.json").read_text(encoding="utf-8-sig"))
path = DATA / "videos.json"
videos = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else []
have = {v["id"] for v in videos}

added = 0
for vid, topic in ticked:
    c = candidates.get(vid)
    if not c or vid in have:
        continue
    videos.append({
        "id": vid, "topic": topic, "title": c["title"], "channel": c["channel"],
        "published": c["published"], "duration": c["duration"], "seconds": c["seconds"],
        "description": c["description"], "note": "", "approved": dt.date.today().isoformat(),
    })
    have.add(vid)
    added += 1

path.write_text(json.dumps(videos, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print(f"{len(ticked)} ticked, {added} added, {len(videos)} videos on the site")
