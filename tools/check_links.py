"""Check every external link in src/ and report the HTTP status (Python 3.9+, stdlib only).

Run:  python tools/check_links.py

A browser-like request is sent to each unique URL. Lines starting with "BAD" need attention.
Some sites (for example FCC or carrier sites) refuse automated requests with 403 even though
the page works in a browser; those are reported as "BLOCKED" and should be opened by hand.
"""
import concurrent.futures as cf
import re
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

# These sites answer automated requests with 400/403/404 but open normally in a browser
# (checked by hand on 2026-12-08). Their errors are reported as BLOCKED, not BAD.
BOT_BLOCKING = ("ftc.gov", "whatsapp.com", "cisa.gov", "dhs.gov", "fcc.gov", "privacy.ca.gov", "finra.org", "about.att.com", "facebook.com")

urls = {}
for page in SRC.rglob("*.html"):
    for href in re.findall(r'href="(https?://[^"]+)"', page.read_text(encoding="utf-8")):
        href = href.replace("&amp;", "&")
        if "phoneprivacylab.com" in href:
            continue
        urls.setdefault(href, set()).add(page.relative_to(SRC).as_posix())


def check(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,*/*", "Accept-Language": "en-US,en;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=25, context=ssl.create_default_context()) as r:
            return url, r.status, r.geturl()
    except urllib.error.HTTPError as e:
        return url, e.code, url
    except Exception as e:  # network errors, timeouts
        return url, f"ERR {type(e).__name__}", url


with cf.ThreadPoolExecutor(max_workers=12) as pool:
    results = sorted(pool.map(check, urls), key=lambda r: str(r[1]))

bad = 0
for url, status, final in results:
    pages = ", ".join(sorted(urls[url])[:3]) + (" ..." if len(urls[url]) > 3 else "")
    if status == 200:
        continue
    host = re.sub(r"^https?://([^/]+).*$", r"\1", url)
    label = "BLOCKED" if status in (401, 403, 429, 999) or host.endswith(BOT_BLOCKING) else "BAD"
    bad += label == "BAD"
    print(f"{label} {status} {url}  [{pages}]")
print(f"\n{len(urls)} unique external links, {sum(1 for r in results if r[1] == 200)} OK (200), {bad} bad")
sys.exit(1 if bad else 0)
