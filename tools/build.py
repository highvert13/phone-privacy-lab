"""Build the public site: src/ -> site/ (Python 3.9+, standard library only).

Run:  python tools/build.py            (uses today's date, UTC)
      python tools/build.py 2026-12-10 (pretend it is that date, for a preview)

What it does
- Copies every file from src/ to a fresh site/ folder.
- Publishes an article only when its "datePublished" (JSON-LD) is today or earlier.
  Scheduled articles stay in src/ and are left out of site/.
- Removes links to scheduled articles from the published pages:
  article cards and list items disappear, links inside sentences become plain text,
  and "Read next" lines keep only published articles.
- Updates the counters marked with data-count (total articles, articles per topic)
  and the "There are N articles here so far" line on topic pages.
- Drops scheduled articles from search-index.json, then rebuilds sitemap.xml and rss.xml.

A GitHub Action runs this every day, so scheduled articles go live on their date.
"""
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, SITE = ROOT / "src", ROOT / "site"
TODAY = sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now(dt.timezone.utc).date().isoformat()

# 1. Find articles, their publish date and topic
articles = {}
for page in sorted((SRC / "blog").glob("*/index.html")):
    slug = page.parent.name
    if slug == "topic":
        continue
    text = page.read_text(encoding="utf-8")
    date = re.search(r'"datePublished":\s*"(\d{4}-\d{2}-\d{2})', text)
    topic = re.search(r'href="/blog/topic/([a-z-]+)/"', text)
    articles[slug] = {"date": date.group(1) if date else "1970-01-01", "topic": topic.group(1) if topic else ""}

live = {s for s, a in articles.items() if a["date"] <= TODAY}
hidden = set(articles) - live

# 2. Fresh copy of src/
if SITE.exists():
    shutil.rmtree(SITE)
shutil.copytree(SRC, SITE)
for slug in hidden:
    shutil.rmtree(SITE / "blog" / slug)

hidden_href = "|".join(re.escape(f"/blog/{s}/") for s in sorted(hidden)) or "(?!)"
A_HIDDEN = re.compile(r'<a\b[^>]*href="(?:' + hidden_href + r')"[^>]*>(.*?)</a>', re.S)


def topic_count(topic):
    return sum(1 for s in live if articles[s]["topic"] == topic)


def plural(n, word):
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def clean(text):
    # whole cards whose heading links to a scheduled article (article teasers)
    text = re.sub(r'\s*<li class="card[^"]*">(?:(?!</li>).)*?<h3><a href="(?:' + hidden_href + r')"(?:(?!</li>).)*?</li>', "", text, flags=re.S)
    # list items that are only a link to a scheduled article
    text = re.sub(r'\s*<li>\s*<a href="(?:' + hidden_href + r')"[^>]*>[^<]*</a>\s*</li>', "", text)
    # card footer links
    text = re.sub(r'\s*<a class="card-link" href="(?:' + hidden_href + r')"[^>]*>.*?</a>', "", text, flags=re.S)

    # "Read next" lines keep published links only
    def read_next(m):
        links = [l for l in re.findall(r'<a href="[^"]+">[^<]*</a>', m.group(0)) if not A_HIDDEN.fullmatch(l)]
        if not links:
            return ""
        joined = links[0] if len(links) == 1 else ", ".join(links[:-1]) + (", and " if len(links) > 2 else " and ") + links[-1]
        return f'<p class="read-next"><strong>Read next:</strong> {joined}.</p>'
    text = re.sub(r'<p class="read-next">.*?</p>', read_next, text, flags=re.S)

    # any other link to a scheduled article becomes plain text
    text = A_HIDDEN.sub(lambda m: m.group(1), text)

    # article cards show the article's own publish date
    def card_date(m):
        card, slug = m.group(0), m.group(1)
        if slug not in articles:
            return card
        d = dt.date.fromisoformat(articles[slug]["date"])
        human = f"{d.strftime('%B')} {d.day}, {d.year}"
        return re.sub(r'<time datetime="[^"]*">[^<]*</time>', f'<time datetime="{d.isoformat()}">{human}</time>', card)
    text = re.sub(r'<li class="card[^"]*">(?:(?!</li>).)*?<h3><a href="/blog/([a-z0-9-]+)/"(?:(?!</li>).)*?</li>', card_date, text, flags=re.S)

    # empty card grids
    text = re.sub(r'<ul class="card-grid[^"]*">\s*</ul>', '<p class="muted">New guides on this topic are on the way.</p>', text)

    # counters
    text = re.sub(r'(<strong data-count="articles">)\d+(</strong>)', lambda m: f"{m.group(1)}{len(live)}{m.group(2)}", text)

    def topic_label(m):
        n = topic_count(m.group(2))
        label = plural(n, "article") if n else "First articles in progress"
        return f"{m.group(1)}{label}</p>"
    text = re.sub(r'(<p data-count="topic:([a-z-]+)">)[^<]*</p>', topic_label, text)
    return text


# cache busting: ?v= is a hash of each CSS/JS file, so browsers fetch a file again only when it changed
VERSION = {}
# JS modules imported by main.js get ?v= too, so a changed module is never served from an old cache
_js = SITE / "js"
_mod_hash = {p.name: hashlib.sha1(p.read_bytes()).hexdigest()[:10] for p in _js.glob("*.js") if p.name != "main.js"}
for p in _js.glob("*.js"):
    src_js = p.read_text(encoding="utf-8")
    new_js = re.sub(r'(["\'])\./([a-z0-9-]+\.js)(?:\?v=[^"\']*)?\1',
                    lambda m: f'{m.group(1)}./{m.group(2)}?v={_mod_hash.get(m.group(2), "1")}{m.group(1)}', src_js)
    if new_js != src_js:
        p.write_text(new_js, encoding="utf-8", newline="\n")
for folder in ("css", "js", "img"):
    for asset in (SITE / folder).glob("*.*"):
        VERSION[f"/{folder}/{asset.name}"] = hashlib.sha1(asset.read_bytes()).hexdigest()[:10]


def bust(text):
    return re.sub(r'((?:href|src|srcset)=")(/(?:css|js|img)/[A-Za-z0-9_.-]+\.(?:css|js|webp|jpg|png|svg))(?:\?v=[^"]*)?"',
                  lambda m: f'{m.group(1)}{m.group(2)}?v={VERSION.get(m.group(2), "1")}"', text)


for page in SITE.rglob("*.html"):
    text = page.read_text(encoding="utf-8")
    new = bust(clean(text))
    rel = page.relative_to(SITE).parts
    if rel[:2] == ("blog", "topic") and len(rel) == 4:
        n = topic_count(rel[2])
        sentence = {0: "The first articles here are on the way.", 1: "There's 1 article here so far."}.get(n, f"There are {n} articles here so far.")
        new = re.sub(r"There(?: are \d+ articles|'s 1 article) here so far\.|The first articles here are on the way\.", sentence, new)
    if new != text:
        page.write_text(new, encoding="utf-8", newline="\n")

# 2b. YouTube videos (data/videos.json, approved through the review issue)
import html as _html

VIDEO_PATH = ROOT / "data" / "videos.json"
VIDEOS = json.loads(VIDEO_PATH.read_text(encoding="utf-8-sig")) if VIDEO_PATH.exists() else []
TOPIC_NAMES = {
    "phone-number-risks": "Phone Number Risks", "verification-privacy": "Verification Privacy",
    "protection-guides": "Protection Guides", "platform-deep-dives": "Platform Deep Dives",
    "research-data": "Research & Data", "opinion": "Opinion & Commentary", "trusted": "More Picks",
}


def no_dashes(s):
    return re.sub(r"\s*[–—]\s*", " - ", s)


def video_card(v):
    vid, title = v["id"], _html.escape(no_dashes(v["title"]))
    secs = int(v.get("seconds") or 0)
    length = f" · {secs // 60}:{secs % 60:02d}" if secs else ""
    note = f'\n            <p>{_html.escape(no_dashes(v["note"]))}</p>' if v.get("note") else ""
    return f'''          <li class="video-card">
            <div class="yt" data-yt="{vid}" data-title="{title}">
              <a class="yt-link" href="https://www.youtube.com/watch?v={vid}" rel="noopener">
                <img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" alt="" width="480" height="360" loading="lazy">
                <span class="yt-play" aria-hidden="true"></span>
                <span class="visually-hidden">Play video: {title}</span>
              </a>
            </div>
            <h3>{title}</h3>
            <p class="muted small">{_html.escape(no_dashes(v["channel"]))}{length} · <a href="https://www.youtube.com/watch?v={vid}" rel="noopener">Watch on YouTube</a></p>{note}
          </li>'''


def video_jsonld(videos):
    items = []
    for i, v in enumerate(videos, 1):
        items.append({"@type": "ListItem", "position": i, "item": {
            "@type": "VideoObject", "name": no_dashes(v["title"]),
            "description": no_dashes(v.get("note") or v.get("description") or v["title"])[:300],
            "thumbnailUrl": f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg",
            "uploadDate": v.get("published"), "duration": v.get("duration"),
            "embedUrl": f"https://www.youtube-nocookie.com/embed/{v['id']}",
            "contentUrl": f"https://www.youtube.com/watch?v={v['id']}"}})
    data = {"@context": "https://schema.org", "@type": "ItemList", "name": "Phone privacy videos", "itemListElement": items}
    return '  <script type="application/ld+json">\n' + json.dumps(data, indent=2, ensure_ascii=False) + "\n  </script>\n"


videos_page = SITE / "videos" / "index.html"
if not VIDEOS:
    if videos_page.exists():
        shutil.rmtree(videos_page.parent)
for page in SITE.rglob("*.html"):
    text = page.read_text(encoding="utf-8")
    new = text
    if not VIDEOS:
        new = re.sub(r'\s*<li><a href="/videos/">Videos</a></li>', "", new)
        new = re.sub(r"\s*<!-- videos:(?:all|topic:[a-z-]+) -->", "", new)
    else:
        def topic_block(m):
            vs = [v for v in VIDEOS if v["topic"] == m.group(1)][:4]
            if not vs:
                return ""
            cards = "\n".join(video_card(v) for v in vs)
            return f'''<section class="section section-alt" aria-labelledby="videos-title">
      <div class="container">
        <h2 id="videos-title">Videos on this topic</h2>
        <ul class="video-grid">
{cards}
        </ul>
        <p><a href="/videos/">See all videos</a></p>
      </div>
    </section>'''
        new = re.sub(r"<!-- videos:topic:([a-z-]+) -->", topic_block, new)
        if "<!-- videos:all -->" in new:
            order = [t for t in TOPIC_NAMES if any(v["topic"] == t for v in VIDEOS)]
            parts = []
            for t in order:
                cards = "\n".join(video_card(v) for v in VIDEOS if v["topic"] == t)
                parts.append(f'<h2 id="{t}">{_html.escape(TOPIC_NAMES[t])}</h2>\n<ul class="video-grid">\n{cards}\n</ul>')
            new = new.replace("<!-- videos:all -->", "\n\n".join(parts))
            new = new.replace("</head>", video_jsonld(VIDEOS) + "</head>", 1)
    if new != text:
        page.write_text(new, encoding="utf-8", newline="\n")

# 3. Search index without scheduled pages
idx_path = SITE / "search-index.json"
if idx_path.exists():
    idx = json.loads(idx_path.read_text(encoding="utf-8-sig"))
    hidden_urls = {f"/blog/{s}/" for s in hidden} | (set() if VIDEOS else {"/videos/"})
    def keep(entry):
        url = entry.get("url", "")
        return not any(url.endswith(h) for h in hidden_urls)
    if isinstance(idx, list):
        idx = [e for e in idx if keep(e)]
    elif isinstance(idx, dict) and isinstance(idx.get("pages"), list):
        idx["pages"] = [e for e in idx["pages"] if keep(e)]
    idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

# 4. Sitemap and RSS from the built site
subprocess.run([sys.executable, str(ROOT / "tools" / "build_feeds.py")], check=True)

print(f"build for {TODAY}: {len(live)} articles live, {len(hidden)} scheduled")
for slug in sorted(hidden, key=lambda s: articles[s]["date"]):
    print(f"  scheduled {articles[slug]['date']}  /blog/{slug}/")
