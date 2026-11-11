"""Second pass: ACL author lists, PMLR bibtex (Whisper), ISCA record (Vistaar), JMLR record, Crossref subtitle (Zobel & Dart)."""
import re
import sys

import requests

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (reference-audit; NLP Weather AI project)"}
get = lambda u: requests.get(u, headers=UA, timeout=40)
strip = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()

for rid, aid in {"R1": "2020.acl-main.560", "R2": "2020.findings-emnlp.445", "R3": "2023.acl-long.235", "R6": "N19-1423",
                 "R8": "N19-1380", "R9": "2020.acl-main.747", "R11": "P19-1078", "R14": "2021.findings-acl.84"}.items():
    bib = get(f"https://aclanthology.org/{aid}.bib").text
    m = re.search(r'author\s*=\s*"(.*?)"\s*,\s*\n\s*\w+\s*=', bib, re.S)
    authors = " ".join(m.group(1).split()) if m else "?"
    print(f"{rid} authors: {authors}")

pmlr = get("https://proceedings.mlr.press/v202/radford23a.html").text
pages = re.search(r"(\d{4,5})-(\d{4,5})", strip(re.search(r'<div id="info".*?</div>', pmlr, re.S).group(0))) if '<div id="info"' in pmlr else None
info = strip(re.search(r'<div id="info".*?</div>', pmlr, re.S).group(0)) if '<div id="info"' in pmlr else strip(pmlr)[:600]
print("R5 PMLR info:", info[:400])
print("R5 PMLR authors:", strip(re.search(r'<span class="authors">(.*?)</span>', pmlr, re.S).group(1)) if 'class="authors"' in pmlr else "?")

isca = strip(get("https://www.isca-archive.org/interspeech_2023/bhogale23_interspeech.html").text)
i = isca.find("Vistaar")
print("R12 ISCA:", isca[i:i + 700])

jm = strip(get("https://jmlr.org/papers/v12/pedregosa11a.html").text)
print("R16 JMLR:", jm[:600])

m = get("https://api.crossref.org/works/10.1145/243199.243258").json()["message"]
print("R18 Crossref title/subtitle:", m.get("title"), m.get("subtitle"))
