"""Extract every external URL from the given files and check it: HTTP status, redirects, final URL, page title.
Usage: python audit/check_all_links.py OUT.json FILE [FILE ...]
Some publishers (ACM, Elsevier, NASA ADS) refuse automated clients with 403/405; those are re-checked in a browser
and recorded as such in REFERENCE_AUDIT.md. Templated API URLs (with {...}) and localhost are skipped."""
import html
import json
import re
import sys
from pathlib import Path

import requests

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (reference-audit; NLP Weather AI project)"}
URL = re.compile(r"https?://[^\s\"'`<>)\]}]+")
found = {}
for f in sys.argv[2:]:
    for u in URL.findall(Path(f).read_text(encoding="utf-8", errors="ignore")):
        u = u.rstrip(".,;:")
        if "127.0.0.1" in u or "localhost" in u or "{" in u or "%" in u.split("?")[0]:
            continue
        found.setdefault(u, set()).add(Path(f).name)
out = []
for u in sorted(found):
    rec = {"url": u, "cited_in": sorted(found[u])}
    try:
        r = requests.get(u, headers=UA, timeout=60, allow_redirects=True)
        rec.update(status=r.status_code, final_url=r.url, redirects=[f"{h.status_code} {h.url}" for h in r.history],
                   content_type=r.headers.get("content-type", "").split(";")[0])
        m = re.search(r"<title[^>]*>(.*?)</title>", r.text if "html" in rec["content_type"] else "", re.S | re.I)
        rec["title"] = html.unescape(" ".join(m.group(1).split())) if m else ""
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {e}"
    out.append(rec)
    hop = f" -> {rec['final_url']}" if rec.get("redirects") else ""
    print(f"{rec.get('status', 'ERR')} {u}{hop} | {rec.get('title', rec.get('error', ''))[:70]} | {', '.join(rec['cited_in'])}")
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"\n{len(out)} URLs; non-200: {sum(1 for r in out if r.get('status') != 200)}")
