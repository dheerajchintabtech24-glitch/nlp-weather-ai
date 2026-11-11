"""HTTP check for every audited URL: status, redirect chain, final URL, content type and page <title>.
Usage: check_links.py OUT.json   (URL list is below; large files are checked with HEAD only)."""
import html
import json
import re
import sys
import time

import requests

sys.stdout.reconfigure(encoding="utf-8")

URLS = [
    # --- report / paper references (authoritative records) ---
    ("R1", "https://aclanthology.org/2020.acl-main.560/"),
    ("R2", "https://aclanthology.org/2020.findings-emnlp.445/"),
    ("R3", "https://aclanthology.org/2023.acl-long.235/"),
    ("R4", "https://arxiv.org/abs/2103.10730"),
    ("R5", "https://proceedings.mlr.press/v202/radford23a.html"),
    ("R5b", "https://arxiv.org/abs/2212.04356"),
    ("R6", "https://aclanthology.org/N19-1423/"),
    ("R7", "https://arxiv.org/abs/1902.10909"),
    ("R8", "https://aclanthology.org/N19-1380/"),
    ("R9", "https://aclanthology.org/2020.acl-main.747/"),
    ("R10", "https://doi.org/10.1017/S1351324920000492"),
    ("R11", "https://aclanthology.org/P19-1078/"),
    ("R12", "https://www.isca-archive.org/interspeech_2023/bhogale23_interspeech.html"),
    ("R12b", "https://arxiv.org/abs/2305.15386"),
    ("R13", "https://doi.org/10.1016/j.procs.2018.03.005"),
    ("R14", "https://aclanthology.org/2021.findings-acl.84/"),
    ("R16", "https://jmlr.org/papers/v12/pedregosa11a.html"),
    ("R17", "https://open-meteo.com/en/docs"),
    ("R18", "https://doi.org/10.1145/243199.243258"),
    ("R19", "https://ui.adsabs.harvard.edu/abs/1966SPhD...10..707L/abstract"),
    # --- datasets, models, libraries, APIs used by the code ---
    ("T-massive-repo", "https://github.com/alexa/massive"),
    ("T-massive-tar", "https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz"),
    ("T-muril-card", "https://huggingface.co/google/muril-base-cased"),
    ("T-muril-rev", "https://huggingface.co/google/muril-base-cased/tree/afd9f36c7923d54e97903922ff1b260d091d202f"),
    ("T-whisper-card", "https://huggingface.co/openai/whisper-small"),
    ("T-whisper-rev", "https://huggingface.co/openai/whisper-small/tree/973afd24965f72e36ca33b3055d56a652f456b4d"),
    ("T-whisper-repo", "https://github.com/openai/whisper"),
    ("T-transformers", "https://github.com/huggingface/transformers"),
    ("T-transformers-pypi", "https://pypi.org/project/transformers/5.22.1/"),
    ("T-torch-pypi", "https://pypi.org/project/torch/2.11.0/"),
    ("T-sklearn-pypi", "https://pypi.org/project/scikit-learn/1.7.2/"),
    ("T-sklearn-linearsvc", "https://scikit-learn.org/1.7/modules/generated/sklearn.svm.LinearSVC.html"),
    ("T-sklearn-tfidf", "https://scikit-learn.org/1.7/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html"),
    ("T-edgetts-repo", "https://github.com/rany2/edge-tts"),
    ("T-edgetts-pypi", "https://pypi.org/project/edge-tts/7.3.1/"),
    ("T-openmeteo-forecast-api", "https://api.open-meteo.com/v1/forecast?latitude=12.97&longitude=77.59&daily=weather_code&forecast_days=1"),
    ("T-openmeteo-geocode-api", "https://geocoding-api.open-meteo.com/v1/search?name=Bengaluru&count=1"),
    ("T-openmeteo-geocode-docs", "https://open-meteo.com/en/docs/geocoding-api"),
    ("T-openmeteo-licence", "https://open-meteo.com/en/licence"),
    ("T-openmeteo-terms", "https://open-meteo.com/en/terms"),
    ("T-osrm-api", "https://router.project-osrm.org/route/v1/driving/77.59,12.97;80.27,13.08?overview=false"),
    ("T-osrm-site", "https://project-osrm.org/"),
    ("T-osrm-demo-policy", "https://github.com/Project-OSRM/osrm-backend/wiki/Demo-server"),
    ("T-google-fonts", "https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;600&family=Noto+Sans+Tamil:wght@400;600&family=Source+Sans+3:wght@400;500;600;700&display=swap"),
]
HEAD_ONLY = {"T-massive-tar"}
UA = {"User-Agent": "Mozilla/5.0 (reference-audit; NLP Weather AI project)"}

out = []
for rid, url in URLS:
    rec = {"id": rid, "url": url}
    try:
        t0 = time.time()
        if rid in HEAD_ONLY:
            r = requests.head(url, allow_redirects=True, timeout=40, headers=UA)
        else:
            r = requests.get(url, allow_redirects=True, timeout=40, headers=UA)
        rec["status"] = r.status_code
        rec["redirects"] = [f"{h.status_code} {h.url}" for h in r.history]
        rec["final_url"] = r.url
        rec["content_type"] = r.headers.get("content-type", "")
        rec["length"] = r.headers.get("content-length") if rid in HEAD_ONLY else len(r.content)
        m = re.search(r"<title[^>]*>(.*?)</title>", r.text if rid not in HEAD_ONLY else "", re.S | re.I)
        rec["title"] = html.unescape(re.sub(r"\s+", " ", m.group(1)).strip()) if m else ""
        rec["seconds"] = round(time.time() - t0, 1)
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {e}"
    out.append(rec)
    print(f"{rid:26} {rec.get('status', 'ERR')} {('-> ' + rec['final_url']) if rec.get('redirects') else ''} | {rec.get('title', rec.get('error', ''))[:90]}", flush=True)
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
