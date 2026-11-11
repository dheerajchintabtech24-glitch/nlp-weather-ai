"""Official bibliographic metadata for each reference: ACL Anthology .bib, arXiv API, Crossref (DOI registry),
PMLR/ISCA/JMLR pages, PyPI JSON for pinned package versions. Writes OUT.json and prints a summary."""
import json
import re
import sys
import xml.etree.ElementTree as ET

import requests

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (reference-audit; NLP Weather AI project; mailto omitted)"}
get = lambda u: requests.get(u, headers=UA, timeout=40)
meta = {}

ACL = {"R1": "2020.acl-main.560", "R2": "2020.findings-emnlp.445", "R3": "2023.acl-long.235", "R6": "N19-1423",
       "R8": "N19-1380", "R9": "2020.acl-main.747", "R11": "P19-1078", "R14": "2021.findings-acl.84"}
for rid, aid in ACL.items():
    bib = get(f"https://aclanthology.org/{aid}.bib").text
    f = dict(re.findall(r'^\s*(\w+)\s*=\s*"(.*?)",?\s*$', bib, re.M))
    meta[rid] = {"source": f"https://aclanthology.org/{aid}.bib", "title": f.get("title"), "author": f.get("author"),
                 "venue": f.get("booktitle"), "year": f.get("year"), "pages": f.get("pages"), "doi": f.get("doi"),
                 "url": f.get("url")}

ARXIV = {"R4": "2103.10730", "R5b": "2212.04356", "R7": "1902.10909", "R12b": "2305.15386"}
ns = {"a": "http://www.w3.org/2005/Atom"}
x = ET.fromstring(get("https://export.arxiv.org/api/query?id_list=" + ",".join(ARXIV.values())).text)
for e in x.findall("a:entry", ns):
    aid = re.search(r"abs/([\d.]+)", e.find("a:id", ns).text).group(1)
    rid = next(k for k, v in ARXIV.items() if v == aid)
    meta[rid] = {"source": f"https://arxiv.org/abs/{aid}", "title": " ".join(e.find("a:title", ns).text.split()),
                 "author": "; ".join(a.find("a:name", ns).text for a in e.findall("a:author", ns)),
                 "published": e.find("a:published", ns).text[:10],
                 "abstract": " ".join(e.find("a:summary", ns).text.split())}

for rid, doi in {"R10": "10.1017/S1351324920000492", "R13": "10.1016/j.procs.2018.03.005", "R18": "10.1145/243199.243258"}.items():
    m = get(f"https://api.crossref.org/works/{doi}").json()["message"]
    meta[rid] = {"source": f"https://api.crossref.org/works/{doi}", "doi": doi, "title": m.get("title", [""])[0],
                 "author": "; ".join(f"{a.get('given', '')} {a.get('family', '')}".strip() for a in m.get("author", [])),
                 "venue": (m.get("container-title") or [""])[0], "volume": m.get("volume"), "issue": m.get("issue"),
                 "pages": m.get("page"), "year": (m.get("issued", {}).get("date-parts") or [[None]])[0][0],
                 "publisher": m.get("publisher"), "resource": m.get("resource", {}).get("primary", {}).get("URL")}

pmlr = get("https://proceedings.mlr.press/v202/radford23a.html").text
meta["R5"] = {"source": "https://proceedings.mlr.press/v202/radford23a.html",
              "bibtex": re.sub(r"\s+", " ", re.search(r"@InProceedings\{.*?\n\}", pmlr, re.S).group(0))[:900] if "@InProceedings" in pmlr else None}
isca = get("https://www.isca-archive.org/interspeech_2023/bhogale23_interspeech.html").text
meta["R12"] = {"source": "https://www.isca-archive.org/interspeech_2023/bhogale23_interspeech.html",
               "text": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", isca))[:1500]}
jmlr = get("https://jmlr.org/papers/v12/pedregosa11a.html").text
meta["R16"] = {"source": "https://jmlr.org/papers/v12/pedregosa11a.html",
               "text": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", jmlr))[:900]}

PINS = {"torch": "2.11.0", "transformers": "5.22.1", "tokenizers": "0.23.3", "safetensors": "0.8.0",
        "huggingface_hub": "2.4.0", "scikit-learn": "1.7.2", "scipy": "1.16.2", "numpy": "2.3.4", "joblib": "1.5.2",
        "requests": "2.34.2", "pytest": "9.0.2", "soundfile": "0.13.1", "edge-tts": "7.3.1"}
meta["pypi"] = {}
for pkg, ver in PINS.items():
    r = get(f"https://pypi.org/pypi/{pkg}/{ver}/json")
    info = r.json()["info"] if r.ok else {}
    meta["pypi"][pkg] = {"version": ver, "status": r.status_code, "licence": info.get("license_expression") or (info.get("license") or "")[:60],
                         "home": (info.get("project_urls") or {}).get("Homepage") or info.get("home_page"),
                         "released": (r.json().get("urls") or [{}])[0].get("upload_time", "")[:10] if r.ok else ""}

json.dump(meta, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, v in meta.items():
    if k == "pypi":
        for p, i in v.items():
            print(f"pypi {p}=={i['version']}: HTTP {i['status']} released {i['released']} licence {i['licence']}")
        continue
    print(f"{k}: {json.dumps({kk: vv for kk, vv in v.items() if kk not in ('abstract', 'text', 'bibtex')}, ensure_ascii=False)[:420]}")
