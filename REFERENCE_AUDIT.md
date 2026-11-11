# Reference audit — NLP Weather AI

**Date:** 2026-11-04 · **Scope:** every external reference and every sourced claim in `README.md`, the website
(`web/index.html` information panel and source links), code comments and docstrings that cite sources, the dataset /
model / API endpoints used by the code, and the IEEE report (`report.tex` / `report.html`, kept outside this repository
at `OneDrive\Desktop\NLP Weather AI report\`). Nothing was committed or pushed. Model weights, the dialect SVM,
training data and benchmark results were not changed (re-hashed against `provenance.json` and the 2026-11-03 backup
manifest: 7/7 model files and 75/75 model, data and report files identical; SVM sha256 `e28da537b812…`).

**Clean reference list:** [REFERENCES.md](REFERENCES.md) (the verified entries only, with what each supports).

**Standard applied:** a reference counts only if a reader can click it, reach the actual source, and find the cited
information there.

| Status | Meaning |
|---|---|
| **VERIFIED** | real, reachable (or registered with the DOI registry when the publisher blocks automated access), and it supports the claim as now worded |
| **PARTIALLY VERIFIED** | the source exists but supports only part of the claim |
| **UNVERIFIED** | authenticity or relevance could not be established |
| **BROKEN** | the destination does not work |

## Method

1. **Inventory.** Every URL, numbered citation, author–year citation, licence statement and dataset/model claim was
   collected from the files above (`audit/check_all_links.py` extracts URLs automatically).
2. **Link check.** Every URL was fetched with redirects followed. Status, redirect chain, final URL and page title
   are recorded in `audit/evidence/links_final.json` (50 URLs) and `links_first_pass.json`.
3. **Bibliographic check.** Titles, authors, venues, pages and DOIs were taken from the publisher's own records:
   ACL Anthology `.bib`, the arXiv API, Crossref (the DOI registry), PMLR, ISCA, JMLR, Semantic Scholar and NIST
   (`audit/fetch_meta.py`, `fetch_meta2.py` → `evidence/meta.json`).
4. **Claim check.** Each citing sentence was compared with the source's official abstract
   (`evidence/abstracts.txt`) and, where the abstract was not enough, with the full text of the paper. Text was
   extracted from the PDF with `audit/pdf_grep.py`; page numbers are given below.
5. **Internal claims.** Numbers attributed to this project were re-derived from the project's own result files and
   models (`audit/check_numbers.py`, `audit/muril_layernorm.py`,
   `experiments/dialect_id_retrain/reply_outcomes.py`).
6. **Corrections.** A claim the source does not support was reworded to what the source says, or moved to a source
   that does support it, after that source was verified. Nothing unsupported was deleted silently; such claims are
   listed under *Unsupported or partially supported claims*.

## Summary

| Group | Items | VERIFIED | PARTIALLY | UNVERIFIED | BROKEN |
|---|---|---|---|---|---|
| Report references (now 21; were 19) — **before** this audit | 19 | 8 | 10 (claims worded beyond their source) | 0 | 1 (stemmer PDF host) |
| Report references — **after** corrections | 21 | 21 | 0 | 0 | 0 |
| Datasets, models, libraries, APIs | 12 | 12 | 0 | 0 | 0 |
| README / website / code items (§3) — before | 10 | 2 | 3 | 4 (README [1]–[13]; lexicon sources ×2; notebook timings) | 1 (missing licence credit) |
| README / website / code items (§3) — after | 10 | 6 | 1 (MuRIL layer-6 figure) | 3 (lexicon sources ×2; notebook timings — flagged) | 0 |

Result: every link in the project now opens the intended source. Three publishers (ACM, Elsevier/ScienceDirect and
NASA ADS) show a bot check to automated clients; those records were verified through the DOI registry and are flagged
for one manual click.

## 1. Report references (final numbering)

HTTP results are for the link printed in the bibliography; ACL DOIs redirect (302) to the ACL Anthology page.
"Claim" is the report sentence that cites the source.

| ID | Reference | Link | Type | HTTP | Intended source | Supports claim | Status | Evidence and correction |
|---|---|---|---|---|---|---|---|---|
| [1] | Joshi et al., *The State and Fate of Linguistic Diversity and Inclusion in the NLP World*, ACL 2020, pp. 6282–6293 | [doi:10.18653/v1/2020.acl-main.560](https://doi.org/10.18653/v1/2020.acl-main.560) | conference paper | 200 | yes | yes, after rewording | **VERIFIED** | The abstract says only a very small number of the world's 7,000+ languages are represented and stresses the disparity in resources. The old wording ("little labelled data for tasks beyond basic text classification", "including widely spoken Indian ones") is not in the source and was replaced with the abstract's claim. |
| [2] | Kakwani et al., *IndicNLPSuite…*, Findings of EMNLP 2020, pp. 4948–4961 | [doi:10.18653/v1/2020.findings-emnlp.445](https://doi.org/10.18653/v1/2020.findings-emnlp.445) | conference paper | 200 | yes | yes, after rewording | **VERIFIED** | The abstract describes corpora, embeddings, language models and IndicGLUE for 11 Indian languages. "Resources … have grown in recent years" became "Large corpora, benchmarks and pre-trained models now exist for 11 major Indian languages". |
| [3] | FitzGerald et al., *MASSIVE…*, ACL 2023, pp. 4277–4302 | [doi:10.18653/v1/2023.acl-long.235](https://doi.org/10.18653/v1/2023.acl-long.235); dataset [github.com/alexa/massive](https://github.com/alexa/massive) | conference paper + dataset | 200 | yes | yes | **VERIFIED** | The abstract gives 1M utterances, 51 languages, 60 intents, and professional translators localising SLURP. The missing pages and DOI were added, and the dataset link was added (v1.1 = 1.0 plus Catalan; CC BY 4.0 per `NOTICE.md`). "Cover the standard written form" became "produced by professional translators localising English commands, so they reflect the standard written language"; the inference is marked as ours. |
| [4] | Khanuja et al., *MuRIL…*, arXiv:2103.10730 | [arXiv](https://arxiv.org/abs/2103.10730); model [google/muril-base-cased](https://huggingface.co/google/muril-base-cased) | preprint + model card | 200 | yes | yes | **VERIFIED** | The abstract: trained on Indian-language text only, augmented with translated and transliterated pairs. The model card: Apache-2.0, 17 languages. Revision `afd9f36` exists. |
| [5] | Radford et al., *Robust Speech Recognition via Large-Scale Weak Supervision*, ICML 2023, PMLR 202, pp. 28492–28518 | [PMLR](https://proceedings.mlr.press/v202/radford23a.html); model [openai/whisper-small](https://huggingface.co/openai/whisper-small) | conference paper + model card | 200 | yes | yes | **VERIFIED** | The pages were missing and were added. "Accuracy falls for languages with less training audio": p. 7 of the paper calls the per-language amount of training data very predictive of zero-shot accuracy (squared correlation 0.83; WER halves per 16× more data), and the model card says the same. Weights Apache-2.0 (card), code MIT. |
| [6] | Devlin et al., *BERT…*, NAACL-HLT 2019, pp. 4171–4186 | [doi:10.18653/v1/N19-1423](https://doi.org/10.18653/v1/N19-1423) | conference paper | 200 | yes | yes, after rewording | **VERIFIED** | "Pre-trained transformers such as BERT changed spoken language understanding" is not a claim of the paper. It was replaced by the abstract's "new state-of-the-art results on eleven NLP tasks". |
| [7] | Chen et al., *BERT for Joint Intent Classification and Slot Filling*, arXiv:1902.10909 | [arXiv](https://arxiv.org/abs/1902.10909) | preprint | 200 | yes | yes, after rewording | **VERIFIED** | Was "joint … works better than separate models on English benchmarks". The paper compares with attention-based RNN and slot-gated models on ATIS and Snips (Table 2, p. 3), and a "No joint" ablation exists on Snips only (Table 3, p. 3); the sentence now says exactly that. "Slot tagger on the last layer, the usual recipe" is supported: p. 2 feeds the final hidden states to the slot softmax and [CLS] to intent. |
| [8] | Schuster et al., *Cross-lingual Transfer Learning for Multilingual Task Oriented Dialog*, NAACL-HLT 2019, pp. 3795–3805 | [doi:10.18653/v1/N19-1380](https://doi.org/10.18653/v1/N19-1380) | conference paper | 200 | yes | yes, after rewording | **VERIFIED** | The dataset (English, Spanish and Thai; weather, alarm, reminder) is in the abstract. "Cross-lingual transfer reduces the data needed" became the abstract's finding: given a few hundred target examples, cross-lingual embeddings and multilingual encoders beat translating the training data. |
| [9] | Bastianelli et al., *SLURP: A Spoken Language Understanding Resource Package*, EMNLP 2020, pp. 7252–7262 | [doi:10.18653/v1/2020.emnlp-main.588](https://doi.org/10.18653/v1/2020.emnlp-main.588) | conference paper | 200 | yes | yes | **VERIFIED** (new) | Added because MASSIVE is a localisation of SLURP (MASSIVE `NOTICE.md`), and the MASSIVE authors ask users to cite both. |
| [10] | Conneau et al., *Unsupervised Cross-lingual Representation Learning at Scale*, ACL 2020, pp. 8440–8451 | [doi:10.18653/v1/2020.acl-main.747](https://doi.org/10.18653/v1/2020.acl-main.747) | conference paper | 200 | yes | yes | **VERIFIED** | The abstract reports large gains on cross-lingual transfer tasks. |
| [11] | Zampieri, Nakov, Scherrer, *Natural language processing for similar languages, varieties, and dialects: A survey*, NLE 26(6), pp. 595–612, 2020 | [doi:10.1017/S1351324920000492](https://doi.org/10.1017/S1351324920000492) | journal survey (paywalled) | 200 | yes | yes, for the narrowed claim | **VERIFIED** | The full text is not openly accessible. The abstract supports only "survey of similar languages, varieties and dialects, including dialect identification". The earlier claim that character n-gram classifiers "remain strong and cheap baselines" could not be checked in this source, so it was moved to [12], which supports it. |
| [12] | Zampieri et al., *Language Identification and Morphosyntactic Tagging: The Second VarDial Evaluation Campaign*, VarDial 2018, pp. 1–17 | [aclanthology.org/W18-3901](https://aclanthology.org/W18-3901/) | workshop report | 200 | yes | yes | **VERIFIED** (new) | §9 (pp. 13–14): the Indo-Aryan task covered Hindi, Braj, Awadhi, Bhojpuri and Magahi. In Table 9 the top system is a character n-gram language-model method (macro-F1 0.958), followed by a linear SVM (0.902), ahead of a character-CNN (0.863) and a BiLSTM (0.836). Used for the dialect-ID claim and the Table I row. |
| [13] | Wu et al., *Transferable Multi-Domain State Generator for Task-Oriented Dialogue Systems*, ACL 2019, pp. 808–819 | [doi:10.18653/v1/P19-1078](https://doi.org/10.18653/v1/P19-1078) | conference paper | 200 | yes | yes, after rewording | **VERIFIED** | "Its benchmark is English" is not stated in the paper (the full text never says "English"). The sentence now says what p. 5 and p. 6 support: MultiWOZ, a human–human corpus; five domains; joint goal accuracy; no study of language changes. Table I row: "MultiWOZ only; no language switches". |
| [14] | Bhogale et al., *Vistaar: Diverse Benchmarks and Training Sets for Indian Language ASR*, Interspeech 2023 | [ISCA archive](https://www.isca-archive.org/interspeech_2023/bhogale23_interspeech.html) (also [arXiv:2305.15386](https://arxiv.org/abs/2305.15386)) | conference paper | 200 | yes | yes, after rewording | **VERIFIED** | Was "general recognisers do considerably worse on Indian languages". Replaced by the abstract's figures: 59 benchmarks; Whisper fine-tuned on 10.7k hours had the lowest WER on 39 of 59, an average reduction of 4.1. Section III-A was reworded to match. |
| [15] | Errattahi et al., *Automatic Speech Recognition Errors Detection and Correction: A Review*, Procedia CS 128, pp. 32–37, 2018 | [doi:10.1016/j.procs.2018.03.005](https://doi.org/10.1016/j.procs.2018.03.005) | journal (open access, CC BY-NC-ND) | 200 → ScienceDirect bot check | yes | yes, after narrowing | **VERIFIED** | ScienceDirect shows an "Are you a robot?" page to automated clients; it was not bypassed. The record and abstract were verified through Crossref and Semantic Scholar. "Errors then propagate into understanding" is not in the abstract; the sentence now says errors remain a main obstacle for speech applications and that detecting and correcting them is its own research area. |
| [16] | Feng et al., *A Survey of Data Augmentation Approaches for NLP*, Findings of ACL-IJCNLP 2021, pp. 968–988 | [doi:10.18653/v1/2021.findings-acl.84](https://doi.org/10.18653/v1/2021.findings-acl.84) | survey | 200 | yes | yes, after rewording | **VERIFIED** | p. 2 calls rule-based techniques easy to implement; §4.1 covers low-resource languages; §5.3 (p. 6) covers label-wise token replacement for sequence tagging. The two citing sentences now say exactly these things. |
| [17] | Ramanathan & Rao, *A Lightweight Stemmer for Hindi*, EACL 2003 Workshop on Computational Linguistics for South Asian Languages, Budapest | [archived PDF](https://web.archive.org/web/20040807183324/http://computing.open.ac.uk/Sites/EACLSouthAsia/Papers/p6-Ramanathan.pdf) | workshop paper | 200 (archive) | yes | yes | **VERIFIED** (was **BROKEN**) | The original hosts are dead: `kbcs.in` returns 404, and `computing.open.ac.uk` redirects to a 403 page. The Internet Archive copy (2004-08-07) is byte-identical (40,101 B, sha256 `e616b1bee8a7965e…`) to the archived copy from `kbcs.in`. The PDF confirms both authors (Ananthakrishnan Ramanathan, NCST; Durgesh D. Rao) and the longest-match suffix stripping (pp. 1, 4). The venue was confirmed from the archived workshop page (14 April 2003, Budapest). Apache Lucene and Snowball cite the same paper. |
| [18] | Pedregosa et al., *Scikit-learn: Machine Learning in Python*, JMLR 12, pp. 2825–2830, 2011 | [jmlr.org](https://jmlr.org/papers/v12/pedregosa11a.html) | journal | 200 | yes | yes | **VERIFIED** | Library citation for the SVM. The version used (1.7.2) and its [LinearSVC documentation](https://scikit-learn.org/1.7/modules/generated/sklearn.svm.LinearSVC.html) are linked from the README. |
| [19] | Open-Meteo, Weather Forecast API documentation and Licence | [docs](https://open-meteo.com/en/docs), [licence](https://open-meteo.com/en/licence) | official documentation | 200 | yes | yes | **VERIFIED** | The docs list every variable we request (`weather_code`, `temperature_2m_max/min`, `precipitation_probability_max`, current weather) and the WMO weather-code table. The licence is CC BY 4.0. |
| [20] | Zobel & Dart, *Phonetic String Matching: Lessons from Information Retrieval*, SIGIR 1996, pp. 166–172 | [doi:10.1145/243199.243258](https://doi.org/10.1145/243199.243258) | conference paper | 403 (ACM Cloudflare check) | yes | yes | **VERIFIED** (via DOI registry) | ACM DL shows a bot challenge to scripts and to the automated browser; it was not bypassed. Crossref confirms the title and subtitle, both authors, the pages and the proceedings. **One manual click recommended.** |
| [21] | Levenshtein, *Binary codes capable of correcting deletions, insertions, and reversals*, Soviet Physics Doklady 10(8), pp. 707–710, 1966 | [NIST DADS record](https://xlinux.nist.gov/dads/HTML/Levenshtein.html) | journal (no DOI, no open full text) | 200 (NASA ADS: 405 bot check) | yes | yes | **VERIFIED** (bibliographic) | The NIST Dictionary of Algorithms and Data Structures gives the definition and the citation, including the Russian original (Doklady Akademii Nauk SSSR 163(4), pp. 845–848, 1965), now added. Do not confuse it with Varshamov and Tenengolts (1965), which has the same English title. |

The bibliography of both report versions is now generated from one verified list, so the two always cite the same
sources in the same order, each with a clickable DOI or URL (25 distinct links in each PDF). Citations are numbered
in order of first use (checked automatically).

## 2. Datasets, models, libraries and APIs used by the code

| Resource (as used) | Link(s) | HTTP | Version / revision check | Licence and terms (official source) | Status |
|---|---|---|---|---|---|
| MASSIVE 1.1 download (`weather_nlp/config.py`) | [tarball](https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz), [repo](https://github.com/alexa/massive) | 200 (HEAD) | 1.1 = 1.0 + Catalan (repo README) | dataset **CC BY 4.0**, code Apache-2.0 ([NOTICE.md](https://github.com/alexa/massive/blob/main/NOTICE.md)) — the README claim "CC BY 4.0" is correct | **VERIFIED** |
| Synthetic dialect data | generated by `scripts/prepare_data.py` | — | — | derived from MASSIVE (CC BY 4.0); the changes (lexicon rewrites) are stated in the README, report and info panel; described as **synthetic, not native-speaker data** everywhere | **VERIFIED** (provenance statement) |
| MuRIL base `afd9f36` | [card](https://huggingface.co/google/muril-base-cased), [revision](https://huggingface.co/google/muril-base-cased/tree/afd9f36c7923d54e97903922ff1b260d091d202f) | 200 | revision exists; local file sha256 recorded in `provenance.json` | Apache-2.0 (card) | **VERIFIED** |
| Whisper small `973afd2` | [card](https://huggingface.co/openai/whisper-small), [revision](https://huggingface.co/openai/whisper-small/tree/973afd24965f72e36ca33b3055d56a652f456b4d), [code](https://github.com/openai/whisper) | 200 | revision exists; downloaded weights sha256 matched HF on 2026-11-03 | weights Apache-2.0 (card), code MIT (GitHub) | **VERIFIED** |
| Open-Meteo Forecast API (`tools/weather.py`) | `https://api.open-meteo.com/v1/forecast` | 200 (with query) | variables match the docs | data CC BY 4.0, **credit link required next to displayed data** ([licence](https://open-meteo.com/en/licence)); free API **non-commercial**, < 10,000 calls/day ([terms](https://open-meteo.com/en/terms)) | **VERIFIED** — licence compliance fixed (see §3) |
| Open-Meteo Geocoding API | `https://geocoding-api.open-meteo.com/v1/search` | 200 with `?name=`; 400 without a query (expected) | [docs](https://open-meteo.com/en/docs/geocoding-api) | as above | **VERIFIED** |
| OSRM demo server (`tools/travel.py`) | `router.project-osrm.org`, [policy](https://github.com/Project-OSRM/osrm-backend/wiki/Demo-server) | 200 | — | non-commercial, at most 1 request/s, no guarantees; route data from OpenStreetMap, **ODbL credit required** ([copyright](https://www.openstreetmap.org/copyright)) | **VERIFIED** — credit added (see §3) |
| edge-tts 7.3.1 | [GitHub](https://github.com/rany2/edge-tts), [PyPI](https://pypi.org/project/edge-tts/7.3.1/) | 200 | version exists (PyPI JSON) | LGPL-3.0 (one file MIT), from the repository `LICENSE` | **VERIFIED** (see flag 6) |
| Transformers 5.22.1 | [GitHub](https://github.com/huggingface/transformers), [PyPI](https://pypi.org/project/transformers/5.22.1/) | 200 | version exists | Apache-2.0 | **VERIFIED** |
| scikit-learn 1.7.2 | [PyPI](https://pypi.org/pypi/scikit-learn/1.7.2/json), [LinearSVC 1.7 docs](https://scikit-learn.org/1.7/modules/generated/sklearn.svm.LinearSVC.html) | 200 | version exists; the docs match the classes used | BSD-3-Clause | **VERIFIED** |
| PyTorch 2.11.0 and the other 10 pins in `requirements.txt` | PyPI JSON API | 200 for all 13 pins | every pinned version exists (the torch HTML page shows a script challenge; its JSON record is 200) | as listed on PyPI | **VERIFIED** |
| Google Fonts stylesheet (`web/index.html`) | CSS URL | 200 | — | — | **VERIFIED** (resource; the two bare origins are `preconnect` hints that return 404 by design and are not references) |

## 3. README, website and code references

| Location | Reference or claim | Finding | Status before → after | Action taken |
|---|---|---|---|---|
| `README.md`, "Where each part of the report is implemented" | numbered [1], [2], [3], [5], [6], [11], [12], [13] | They point to the original project report, whose bibliography is not in the repository, so the numbers cannot be resolved | UNVERIFIED → VERIFIED | Replaced with direct links to the verified sources (Whisper, Ramanathan & Rao, MuRIL, MASSIVE). The [11]/[12] rows describe our own design: their markers were removed and each row now names the test that checks it (`test_grounded_responses_all_languages`). A note explains the change. |
| `README.md` setup and `scripts/download_data.py` | "MASSIVE 1.1 (CC BY 4.0)" | Correct per MASSIVE `NOTICE.md` | VERIFIED | Linked from the new *Sources and licences* section. |
| `README.md`, MuRIL degeneracy | gain ~0.015, mean \|h\| ~0.005, cosine 0.98 (layer 12) vs 0.48 (layer 6) | Re-measured: gain 0.0151, \|h\| 0.0048, cosine 0.971 at layer 12; layer 6 gave **0.195**, not 0.48 (it depends on the probe sentences) | PARTIALLY VERIFIED | Original numbers kept; re-measurement and caveat added (`audit/muril_layernorm.py`, `evidence/muril_layernorm.txt`). The report now uses the measured values. |
| `README.md`, Results | "lifts every Tamil dialect by ~6 span-F1 points" | The result files give Chennai 6.2, Kongu 4.9, Madurai 4.5, Nellai 6.6 | incorrect → VERIFIED | Corrected to "4.5–6.6 (per dialect listed)"; the report too. |
| `README.md`, dialect data | "written from documented dialect features" | The documents used were never recorded | UNVERIFIED (flagged) | Sentence kept, marked as unreferenced, and "not native-speaker data" stated. |
| `weather_nlp/preprocessing/stemmers.py` | "after Ananthakrishnan & Rao (2003)" | Ananthakrishnan is the first author's given name; the surname is Ramanathan | PARTIALLY → VERIFIED | Docstring now reads Ramanathan & Rao (2003), with the venue and the archived URL (comment only; behaviour unchanged; 19/19 tests pass). |
| `web/index.html`, weather card | — | The site displayed Open-Meteo data and OSRM/OpenStreetMap-derived travel times **without the required credit** (CC BY 4.0 and ODbL) | BROKEN (compliance) → VERIFIED | Added "Weather data by Open-Meteo.com (CC BY 4.0) · travel routes by OSRM, map data © OpenStreetMap contributors", with links. Checked on the live site: links render and the page works. |
| `web/index.html`, information panel | "final LayerNorm on the public checkpoint is near-degenerate"; "templates lexicalise WMO codes"; "Numbers in answers come only from the weather API"; "Dialect train/test rewrites are synthetic" | Re-measured; Open-Meteo WMO table; covered by `test_grounded_responses_all_languages`; accurate | VERIFIED | Added a *Sources* line linking MASSIVE (paper and data), MuRIL, Whisper, Open-Meteo (docs and licence), OSRM/OpenStreetMap and VarDial 2018. |
| `weather_nlp/resources/hi_dialects.json`, `ta_dialects.json` (`note`) | "written from well-known dialect features" | Same as the README dialect-data row: no sources recorded | UNVERIFIED (flagged) | Not edited: these files generate training data, which must not change. |
| `notebooks/train_on_colab.ipynb` | "~15–25 min each on a T4", "~5 s per training step" on a laptop | Unmeasured estimates (no GPU here). The measured CPU step here was 2.2 s (`provenance.json`). | UNVERIFIED (flagged) | Not edited. |

## 4. Internal claims checked against project evidence

| Claim (report / README) | Evidence | Result |
|---|---|---|
| Every number in Tables II and III, dialect-ID F1, Haryanvi, Hindi normalisation, all-60 intents, seq2seq, deployed-vs-original gap | `audit/check_numbers.py` → `evidence/check_numbers.txt` (reads `reports/*.json`) | 21/21 checks match |
| "A standard question receives a dialect reply in only 0.9% of cases" | `experiments/dialect_id_retrain/reply_outcomes.py` → `evidence/reply_outcomes.txt` (the deployed SVM is the row named `filtered`) | reproduced: 0.9% on both test splits |
| MuRIL-base 237.6 M parameters; 29 min training, 750 steps, 3.35 GB peak RAM, Ryzen 7 7735U | `models/nlu/muril_dialect_retrained/provenance.json`, tensor count of `encoder/model.safetensors` | 237,556,224 parameters; 29 min; 3.35 GB; CPU matches |
| MuRIL final-layer statistics | `evidence/muril_layernorm.txt` | gain, magnitude and layer-12 cosine reproduced; layer-6 cosine is sample-dependent (report updated) |
| Spoken questions reaching the right city: 7 → 13 of 16; Whisper time 2.4–6.2 s | `evidence/backend_7860_v2.jsonl`, `extra_7860_v2.jsonl` (`asr_s`), `suite_7860.txt` | reproduced from the saved runs; synthetic (edge-tts) voices, as the report states |
| 431 false city corrections in 13,934 typed sentences (ungated version); 18 of 1,320 mapped and all correct (final) | `evidence/fix_eval_v1.txt`, `fix_eval_v5.txt` | match |
| 10,365 typed turns identical before and after the speech-only matcher | `evidence/typed_diff.txt` | "0 differ" |
| "The rest of the pipeline answered in about 0.4 s" | browser timing logs during testing; not saved as a file | **PARTIALLY VERIFIED** (flag 5) |

## 5. Corrections made

| File | Change |
|---|---|
| `report.tex`, `report.html` | 11 claim rewordings to match their sources (§1: [1], [2], [3], [6], [7], [8], [11]→[12], [13], [14], [15], [16]; Table I rows for [7], [8], [3], [12], [13], [14]); MuRIL layer-6 figure; Tamil gain range 4.5–6.6; MASSIVE 1.1 version and licence; two references added ([9] SLURP, [12] VarDial 2018); pages added for [3] and [5]; venue completed for [17]; Russian original added for [21]; a DOI or URL on every reference; clickable links (hyperref in LaTeX). Both PDFs rebuilt (6 pages; the links add half a page). |
| `README.md` | Unresolvable [1]–[13] replaced with verified links; *Sources and licences* section added; Tamil gain corrected; MuRIL re-measurement note; dialect-lexicon sourcing flagged; "not native-speaker data" stated. |
| `web/index.html` | Required Open-Meteo (CC BY 4.0) and OSRM/OpenStreetMap (ODbL) credit next to the weather card; *Sources* line in the info panel. |
| `weather_nlp/preprocessing/stemmers.py` | Docstring citation corrected (author surname, venue, archived URL). |
| `audit/` (new) | Verification scripts and evidence files listed above; this file. |

## 6. Unsupported or partially supported claims (flagged, not removed)

1. **Dialect lexicons "written from documented / well-known dialect features"** (`README.md`, `resources/*_dialects.json`) — no source was recorded for any lexicon entry. Native-speaker review is still required, as the README already says.
2. **Two design rows in the README** ("tool router … grounded answer", "rendering in the requested language") — design statements with no external source; checked by an automated test, not by a citation.
3. **MuRIL layer-6 cosine 0.48** (`README.md`) — not reproduced (0.195 on our probe); the qualitative claim holds.
4. **Notebook timing estimates** (T4 GPU 15–25 min, ~5 s per CPU step) — not measured.
5. **"About 0.4 s" answer time** in the report — observed in browser timing logs during testing, not saved as evidence.
6. **edge-tts** is an unofficial client of Microsoft Edge's online text-to-speech service; the project does not document the terms of that service.
7. **Dialect results are on synthetic data** — already stated in the README, the report and the website; repeated here because they likely over-estimate real-dialect performance.

## 7. Outstanding issues

- **Three bot-protected publisher pages** (ACM DL for [20]; ScienceDirect for [15]; NASA ADS, not used as the link for [21]) could not be opened by an automated browser, and the bot checks were not bypassed. Their records were verified through Crossref, Semantic Scholar and NIST. A reviewer should open the [15] and [20] DOIs once by hand.
- **[11] full text is paywalled** — only abstract-level support was possible; the strong claim now rests on [12].
- **[17]'s original hosts are dead** — the report links the Internet Archive copy.
- **[21] has no online full text** — the citation rests on the NIST record.
- **The original project report's bibliography** (by the repository owner) is not in the repository, so its numbering could not be audited. If those numbers must be restored, the original list is needed.
- **Service terms:** the free Open-Meteo API and the OSRM demo server are for non-commercial use, which fits an academic project; a public or commercial deployment needs a paid Open-Meteo plan and a self-hosted router.
- Nothing is committed or pushed.

## 8. Re-running the checks

```powershell
cd "C:\College\Subjects\sem 5\Natural Language Processing\Weather AI Assistant"
python audit\check_all_links.py audit\evidence\links_final.json README.md web\index.html weather_nlp\config.py weather_nlp\tools\weather.py "<report folder>\report.tex" "<report folder>\report.html"
python audit\fetch_meta.py audit\evidence\meta.json       # publisher metadata and PyPI pins
python audit\abstracts.py audit\evidence\meta.json         # official abstracts for the claim check
python audit\check_numbers.py .                            # report numbers vs reports/*.json
$env:HF_HUB_OFFLINE = "1"; $env:HF_HUB_CACHE = "$PWD\models\hf_cache\hub"; python audit\muril_layernorm.py # MuRIL final-layer statistics
```
