"""Daily check of the source pages behind the Phone Verification Requirements Database.

Run:  python tools/monitor_sources.py

For every link in the database table (src/research/phone-verification-requirements/index.html)
it downloads the page, takes a fingerprint of its readable text and compares it with
data/source-monitor.json. It prints a report and writes data/source-report.md when something
needs attention:
- CHANGED  the page text differs from the last run: re-check that row by hand;
- BROKEN   the page stopped answering 200 (it worked before);
- BLOCKED  the site refuses automated requests (cannot be monitored, check by hand now and then).
The GitHub Action "Monitor database sources" runs this daily and opens an issue from the report.
Exit code: 0 always (the report file decides whether an issue is opened).
"""
import datetime as dt
import hashlib
import html
import json
import re
import ssl
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "src" / "research" / "phone-verification-requirements" / "index.html"
STATE = ROOT / "data" / "source-monitor.json"
REPORT = ROOT / "data" / "source-report.md"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
TODAY = dt.datetime.now(dt.timezone.utc).date().isoformat()

table = re.search(r"<tbody>(.*?)</tbody>", PAGE.read_text(encoding="utf-8"), re.S).group(1)
sources = {}
for row in re.findall(r"<tr\b.*?</tr>", table, re.S):
    name = re.sub(r"<[^>]+>", "", re.search(r"<th[^>]*>(.*?)</th>", row, re.S).group(1)).strip()
    for url in re.findall(r'href="(https?://[^"]+)"', row):
        sources.setdefault(html.unescape(url), name)


def fingerprint(raw):
    text = re.sub(r"(?is)<(script|style|noscript|svg|head|nav|header|footer)\b.*?</\1>", " ", raw)
    main = re.search(r"(?is)<(main|article)\b.*?</\1>", text)
    text = main.group(0) if main else text
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"\d", "", text)            # dates, counters, view numbers
    text = " ".join(text.split()).lower()
    return hashlib.sha256(text.encode()).hexdigest()[:16], len(text)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=30, context=ssl.create_default_context()) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return f"ERR {type(e).__name__}", ""


state = json.loads(STATE.read_text(encoding="utf-8-sig")) if STATE.exists() else {}
issues = []
for url, name in sources.items():
    status, body = fetch(url)
    prev = state.get(url, {})
    entry = {"platform": name, "status": status, "last_run": TODAY,
             "hash": prev.get("hash"), "last_changed": prev.get("last_changed"), "last_ok": prev.get("last_ok")}
    if status == 200:
        digest, size = fingerprint(body)
        entry["last_ok"] = TODAY
        if prev.get("hash") and prev["hash"] != digest:
            entry["last_changed"] = TODAY
            issues.append(f"- **CHANGED** {name}: {url}")
        entry["hash"] = digest
    elif prev.get("status") == 200:
        issues.append(f"- **BROKEN** {name}: {url} (now {status})")
    state[url] = entry
    print(f"{status!s:>8}  {name:<18} {url}")

STATE.parent.mkdir(exist_ok=True)
STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
blocked = sorted({s["platform"] for s in state.values() if s["status"] != 200})
if issues:
    REPORT.write_text(
        f"Source check {TODAY}: some database sources need a manual look.\n\n" + "\n".join(issues) +
        "\n\nOpen each page, compare it with the row in src/research/phone-verification-requirements/index.html, "
        "and update the row if the rules changed.\n", encoding="utf-8", newline="\n")
elif REPORT.exists():
    REPORT.unlink()
print(f"\n{len(sources)} sources, {len(issues)} need attention; not monitorable (blocked): {', '.join(blocked) or 'none'}")
