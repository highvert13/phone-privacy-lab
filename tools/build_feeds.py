"""Rebuild site/sitemap.xml and site/rss.xml from the pages in site/ (Python 3.9+, stdlib only).

Run after adding or removing a page:  python tools/build_feeds.py

- sitemap.xml: every page with a canonical URL, except pages marked noindex (search) and 404.
- rss.xml: every article in site/blog/<slug>/index.html (topic pages excluded), newest first.
"""
import datetime as dt
import html
import re
from email.utils import format_datetime
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "site"
BASE = "https://phoneprivacylab.com"


def meta(text, pattern):
    m = re.search(pattern, text, re.S)
    return html.unescape(m.group(1).strip()) if m else ""


pages, articles = [], []
for page in sorted(SITE.rglob("index.html")):
    text = page.read_text(encoding="utf-8")
    url = meta(text, r'<link rel="canonical" href="([^"]+)"')
    if not url or re.search(r'<meta name="robots" content="[^"]*noindex', text):
        continue
    modified = meta(text, r'"dateModified":\s*"([0-9-]{10})') or meta(text, r'<time datetime="([0-9-]{10})"') or dt.date.today().isoformat()
    pages.append((url, modified))
    rel = page.relative_to(SITE).parts
    if rel[0] == "blog" and len(rel) == 3:
        published = meta(text, r'"datePublished":\s*"([0-9-]{10})') or modified
        articles.append((published, url, meta(text, r"<h1[^>]*>(.*?)</h1>"), meta(text, r'<meta name="description" content="([^"]*)"')))

pages.sort(key=lambda p: (p[0] != BASE + "/", p[0]))
sitemap = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
sitemap += [f"  <url><loc>{u}</loc><lastmod>{m}</lastmod></url>" for u, m in pages]
sitemap.append("</urlset>")
(SITE / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8", newline="\n")

articles.sort(key=lambda a: (a[0], a[1]), reverse=True)
esc = lambda s: html.escape(re.sub(r"<[^>]+>", "", s), quote=False)
rss = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0"><channel>',
       f"    <title>Phone Privacy Lab</title><link>{BASE}/</link>",
       "    <description>Independent research on phone verification privacy by Daniel Moore.</description>",
       "    <language>en</language>"]
for published, url, title, desc in articles:
    date = format_datetime(dt.datetime.fromisoformat(published).replace(tzinfo=dt.timezone.utc))
    rss.append(f"    <item><title>{esc(title)}</title><link>{url}</link><guid>{url}</guid><pubDate>{date}</pubDate><description>{esc(desc)}</description></item>")
rss.append("</channel></rss>")
(SITE / "rss.xml").write_text("\n".join(rss) + "\n", encoding="utf-8", newline="\n")
print(f"sitemap.xml: {len(pages)} URLs, rss.xml: {len(articles)} articles")
