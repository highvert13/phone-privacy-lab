"""Quick checks for the static site in ../site (Python 3.9+, standard library only).

Run after any edit:  python tools/check_site.py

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

SITE = Path(__file__).resolve().parent.parent / "site"
errors, warnings = [], []


def exists(path: str) -> bool:
    if path == "/":
        return True
    target = SITE / path.strip("/")
    return target.is_file() or (target / "index.html").is_file()


for page in sorted(SITE.rglob("*.html")):
    rel = page.relative_to(SITE).as_posix()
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

# collapse repeated missing-link warnings
missing = {}
for w in warnings:
    page, link = w.split(": link to a page that does not exist yet: ")
    missing.setdefault(link, []).append(page)
for link, pages in sorted(missing.items()):
    print(f"WARN  missing page {link} (linked from {len(pages)} page(s))")
for e in errors:
    print("ERROR", e)
print(f"\n{len(list(SITE.rglob('*.html')))} pages, {len(missing)} missing link targets, {len(errors)} errors")
sys.exit(1 if errors else 0)
