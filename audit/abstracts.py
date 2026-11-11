"""Print the official abstract of every academic reference (ACL Anthology page, arXiv API, Crossref) for claim checks."""
import json
import re
import sys

import requests

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (reference-audit; NLP Weather AI project)"}
strip = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()
meta = json.load(open(sys.argv[1], encoding="utf-8"))

for rid, aid in {"R1": "2020.acl-main.560", "R2": "2020.findings-emnlp.445", "R3": "2023.acl-long.235", "R6": "N19-1423",
                 "R8": "N19-1380", "R9": "2020.acl-main.747", "R11": "P19-1078", "R14": "2021.findings-acl.84"}.items():
    page = requests.get(f"https://aclanthology.org/{aid}/", headers=UA, timeout=40).text
    m = re.search(r'<div class="card-body acl-abstract">(.*?)</div>', page, re.S)
    print(f"\n### {rid} ({aid}) ABSTRACT:\n{strip(m.group(1)) if m else 'NOT FOUND'}")
for rid in ("R4", "R5b", "R7", "R12b"):
    print(f"\n### {rid} ({meta[rid]['source']}) ABSTRACT:\n{meta[rid]['abstract']}")
for rid, doi in {"R10": "10.1017/S1351324920000492", "R13": "10.1016/j.procs.2018.03.005"}.items():
    m = requests.get(f"https://api.crossref.org/works/{doi}", headers=UA, timeout=40).json()["message"]
    print(f"\n### {rid} (Crossref {doi}) ABSTRACT:\n{strip(m.get('abstract', 'NO ABSTRACT IN CROSSREF'))}")
