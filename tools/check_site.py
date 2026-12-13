"""Quick checks for the static site in ../site (Python 3.9+, standard library only).

Run after any edit:  python tools/check_site.py        (checks src/)
                     python tools/check_site.py site   (checks the built site)

Checks every HTML page for:
- exactly one <h1>
- internal links and form actions that point to pages which do not exist
- internal page links without the trailing slash (/contact must be /contact/)
- canonical URL present and ending with a slash
- en dashes and em dashes in visible text (editorial rule)
- valid JSON in <script type="application/ld+json">
"""
import html
import json
import re
import sys
from pathlib import Path

# default: the source pages in src/; pass "site" to check the built output
SITE = Path(__file__).resolve().parent.parent / (sys.argv[1] if len(sys.argv) > 1 else "src")
errors, warnings, style = [], [], []
# SMSFAST commercial keywords: never a target keyword (title, H1, URL) on this site
FORBIDDEN = ["receive sms online", "temporary phone number", "virtual numbers for verification", "virtual number for verification"]


def exists(path: str) -> bool:
    if path == "/":
        return True
    target = SITE / path.strip("/")
    return target.is_file() or (target / "index.html").is_file()


for page in sorted(SITE.rglob("*.html")):
    rel = page.relative_to(SITE).as_posix()
    if re.fullmatch(r"google[0-9a-f]+\.html", rel):
        continue  # Search Console verification file, not a page
    text = page.read_text(encoding="utf-8")

    if rel != "404.html" and text.count("<h1") != 1:
        errors.append(f"{rel}: expected exactly one <h1>, found {text.count('<h1')}")

    canonical = re.search(r'<link rel="canonical" href="([^"]+)"', text)
    if rel != "404.html":
        if not canonical:
            errors.append(f"{rel}: missing canonical")
        elif not canonical.group(1).endswith("/"):
            errors.append(f"{rel}: canonical must end with '/': {canonical.group(1)}")

    for attr, link in re.findall(r'(href|action)="(/[^"#?]*)', text):
        last = link.rsplit("/", 1)[-1]
        if link != "/" and "." not in last and not link.endswith("/"):
            errors.append(f"{rel}: internal link without trailing slash: {link}")
        if link.startswith("/api/"):
            continue
        if not exists(link):
            warnings.append(f"{rel}: link to a page that does not exist yet: {link}")

    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        try:
            json.loads(block)
        except json.JSONDecodeError as exc:
            errors.append(f"{rel}: invalid JSON-LD: {exc}")

    visible = re.sub(r"<(script|style)\b.*?</\1>", " ", text, flags=re.S)
    visible = html.unescape(re.sub(r"<[^>]+>", " ", visible))
    if re.search("[–—]", visible):
        errors.append(f"{rel}: contains an en dash or em dash")

    if rel != "404.html":
        title = re.search(r"<title>(.*?)</title>", text, re.S)
        title = html.unescape(title.group(1).strip()) if title else ""
        if not title or len(title) > 60:
            errors.append(f"{rel}: <title> must be 1 to 60 chars, has {len(title)}")
        desc = re.search(r'<meta name="description" content="([^"]*)"', text)
        desc = html.unescape(desc.group(1)) if desc else ""
        if not 110 <= len(desc) <= 160:
            style.append(f"{rel}: meta description is {len(desc)} chars (target 120 to 155)")
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
        target = (title + " " + (h1.group(1) if h1 else "") + " " + rel).lower()
        for kw in FORBIDDEN:
            if kw in target or kw.replace(" ", "-") in target:
                errors.append(f"{rel}: forbidden SMSFAST keyword '{kw}' in title, H1 or URL")

    # sentence length: only prose inside <main>; tables are data
    main = re.search(r"<main\b.*?</main>", text, re.S)
    prose = main.group(0) if main else ""
    prose = re.sub(r"<(script|style|table|form|nav)\b.*?</\1>", "\n", prose, flags=re.S)
    # cited document titles in the Sources list are quotes, not our prose
    prose = re.sub(r'<section class="sources".*?</section>', "\n", prose, flags=re.S)
    prose = re.sub(r"</(h1|h2|h3|h4|p|li|td|th|caption|summary|div|dt|dd|figcaption)>|<br\s*/?>", "\n", prose)
    prose = html.unescape(re.sub(r"<[^>]+>", " ", prose))
    for line in prose.split("\n"):
        line = " ".join(line.split())
        if not line or line.endswith(":"):
            continue
        for sentence in re.split(r"(?<=[.?!])\s+|(?<=[.?!][\"”])\s+", line):
            if len(sentence.split()) > 20:
                style.append(f"{rel}: sentence over 20 words ({len(sentence.split())}): {sentence[:80]}...")

# collapse repeated missing-link warnings
missing = {}
for w in warnings:
    page, link = w.split(": link to a page that does not exist yet: ")
    missing.setdefault(link, []).append(page)
for link, pages in sorted(missing.items()):
    print(f"WARN  missing page {link} (linked from {len(pages)} page(s))")
for s in style:
    print("STYLE", s)
for e in errors:
    print("ERROR", e)
print(f"\n{len(list(SITE.rglob('*.html')))} pages, {len(missing)} missing link targets, {len(style)} style warnings, {len(errors)} errors")
sys.exit(1 if errors else 0)
