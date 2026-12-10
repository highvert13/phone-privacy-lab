"""Publish today's videos: move the best queued videos to data/videos.json (Python 3.9+, stdlib only).

Run:  python tools/publish_videos.py

Takes selection.videos_per_day videos from data/video-queue.json (highest priority, then highest score),
with at most selection.max_per_topic_per_day per topic, so each day covers different topics.
Runs once per day: if videos were already published today, it does nothing.
A video's "note" (1 to 3 sentences from Daniel, friendly tone) is shown on the site when filled in.
"""
import datetime as dt
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
SEL = json.loads((DATA / "video-config.json").read_text(encoding="utf-8-sig"))["selection"]
TODAY = dt.datetime.now(dt.timezone.utc).date().isoformat()


def load(name, default):
    p = DATA / name
    return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else default


def save(name, data):
    (DATA / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


videos, queue = load("videos.json", []), load("video-queue.json", [])
if any(v.get("approved") == TODAY for v in videos):
    print("videos already published today")
    raise SystemExit(0)

queue.sort(key=lambda q: (-q.get("priority", 0), -q.get("score", 0)))
have = {v["id"] for v in videos}
picked, per_topic = [], {}
for q in queue:
    if len(picked) >= SEL["videos_per_day"]:
        break
    if q["id"] in have or per_topic.get(q["topic"], 0) >= SEL["max_per_topic_per_day"]:
        continue
    picked.append(q)
    per_topic[q["topic"]] = per_topic.get(q["topic"], 0) + 1

for q in picked:
    videos.append({**{k: q.get(k) for k in ("id", "topic", "title", "channel", "published", "duration", "seconds", "description")},
                   "note": q.get("note", ""), "approved": TODAY})
queue = [q for q in queue if q["id"] not in {p["id"] for p in picked} and q["id"] not in have]
save("videos.json", videos)
save("video-queue.json", queue)
print(f"published {len(picked)} today ({', '.join(p['channel'] for p in picked)}); {len(queue)} left in queue; {len(videos)} on the site")
