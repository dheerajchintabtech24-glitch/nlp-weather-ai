# References — NLP Weather AI

The verified reference list for this project: the IEEE report's bibliography (same numbering) and the datasets,
models, services and libraries the code uses. Every entry was checked against the publisher's own record and its
claim against the source text; the method, evidence files and every correction are in
[REFERENCE_AUDIT.md](REFERENCE_AUDIT.md) (audit date 2026-11-04). Author lists were re-checked on 2026-11-04 against
the ACL Anthology `.bib` records, the arXiv API, PMLR, ISCA, Crossref and, for [17], the archived PDF itself.

**Status:** all 21 report references and all 12 resources are **VERIFIED**. Three publisher sites (ACM, ScienceDirect,
NASA ADS) show a bot check to automated clients; those three were verified through the DOI registry (Crossref),
Semantic Scholar or NIST instead, and are marked *one manual click recommended*. Claims the project makes without a
source are listed separately at the end; they are not supported by anything below.

## Report bibliography

| # | Authors / organisation | Title | Venue, year | Link | Type | Status | Supports (in the report) |
|---|---|---|---|---|---|---|---|
| 1 | P. Joshi, S. Santy, A. Budhiraja, K. Bali, M. Choudhury | The State and Fate of Linguistic Diversity and Inclusion in the NLP World | ACL 2020, pp. 6282–6293 | [doi:10.18653/v1/2020.acl-main.560](https://doi.org/10.18653/v1/2020.acl-main.560) | conference paper | VERIFIED | Only a small fraction of the world's languages are represented in NLP; resources are unevenly distributed |
| 2 | D. Kakwani et al. | IndicNLPSuite: Monolingual Corpora, Evaluation Benchmarks and Pre-trained Multilingual Language Models for Indian Languages | Findings of EMNLP 2020, pp. 4948–4961 | [doi:10.18653/v1/2020.findings-emnlp.445](https://doi.org/10.18653/v1/2020.findings-emnlp.445) | conference paper | VERIFIED | Corpora, benchmarks and pre-trained models now exist for 11 major Indian languages |
| 3 | J. FitzGerald et al. | MASSIVE: A 1M-Example Multilingual Natural Language Understanding Dataset with 51 Typologically-Diverse Languages | ACL 2023, pp. 4277–4302 | [doi:10.18653/v1/2023.acl-long.235](https://doi.org/10.18653/v1/2023.acl-long.235); data [github.com/alexa/massive](https://github.com/alexa/massive) | conference paper + dataset | VERIFIED | Training data: 51 languages, 60 intents, professional translators localising SLURP (so standard written language) |
| 4 | S. Khanuja et al. | MuRIL: Multilingual Representations for Indian Languages | arXiv:2103.10730, 2021 | [arXiv](https://arxiv.org/abs/2103.10730); model [google/muril-base-cased](https://huggingface.co/google/muril-base-cased) | preprint + model card | VERIFIED | NLU encoder: trained on Indian-language text, with translated and transliterated pairs |
| 5 | A. Radford, J. W. Kim, T. Xu, G. Brockman, C. McLeavey, I. Sutskever | Robust Speech Recognition via Large-Scale Weak Supervision | ICML 2023, PMLR 202, pp. 28492–28518 | [PMLR](https://proceedings.mlr.press/v202/radford23a.html); model [openai/whisper-small](https://huggingface.co/openai/whisper-small) | conference paper + model card | VERIFIED | Speech recognition; accuracy depends strongly on the amount of training audio per language (p. 7) |
| 6 | J. Devlin, M.-W. Chang, K. Lee, K. Toutanova | BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding | NAACL-HLT 2019, pp. 4171–4186 | [doi:10.18653/v1/N19-1423](https://doi.org/10.18653/v1/N19-1423) | conference paper | VERIFIED | Pre-trained transformers set new state-of-the-art results on eleven NLP tasks |
| 7 | Q. Chen, Z. Zhuo, W. Wang | BERT for Joint Intent Classification and Slot Filling | arXiv:1902.10909, 2019 | [arXiv](https://arxiv.org/abs/1902.10909) | preprint | VERIFIED | Joint intent + slot head on the last layer; compared on ATIS and Snips (Tables 2–3) |
| 8 | S. Schuster, S. Gupta, R. Shah, M. Lewis | Cross-lingual Transfer Learning for Multilingual Task Oriented Dialog | NAACL-HLT 2019, pp. 3795–3805 | [doi:10.18653/v1/N19-1380](https://doi.org/10.18653/v1/N19-1380) | conference paper | VERIFIED | With a few hundred target examples, multilingual encoders beat translating the training data |
| 9 | E. Bastianelli, A. Vanzo, P. Swietojanski, V. Rieser | SLURP: A Spoken Language Understanding Resource Package | EMNLP 2020, pp. 7252–7262 | [doi:10.18653/v1/2020.emnlp-main.588](https://doi.org/10.18653/v1/2020.emnlp-main.588) | conference paper | VERIFIED | The English source corpus that MASSIVE localises (MASSIVE asks users to cite both) |
| 10 | A. Conneau et al. | Unsupervised Cross-lingual Representation Learning at Scale | ACL 2020, pp. 8440–8451 | [doi:10.18653/v1/2020.acl-main.747](https://doi.org/10.18653/v1/2020.acl-main.747) | conference paper | VERIFIED | Multilingual pre-training gives large gains on cross-lingual transfer |
| 11 | M. Zampieri, P. Nakov, Y. Scherrer | Natural language processing for similar languages, varieties, and dialects: A survey | Natural Language Engineering 26(6), pp. 595–612, 2020 | [doi:10.1017/S1351324920000492](https://doi.org/10.1017/S1351324920000492) | journal survey (paywalled) | VERIFIED (abstract) | Survey of dialect NLP, including dialect identification (narrowed to what the abstract says) |
| 12 | M. Zampieri et al. | Language Identification and Morphosyntactic Tagging: The Second VarDial Evaluation Campaign | VarDial 2018, pp. 1–17 | [aclanthology.org/W18-3901](https://aclanthology.org/W18-3901/) | workshop report | VERIFIED | Indo-Aryan dialect ID (Hindi, Braj, Awadhi, Bhojpuri, Magahi): character n-gram and linear SVM systems lead (§9, Table 9) |
| 13 | C.-S. Wu, A. Madotto, E. Hosseini-Asl, C. Xiong, R. Socher, P. Fung | Transferable Multi-Domain State Generator for Task-Oriented Dialogue Systems | ACL 2019, pp. 808–819 | [doi:10.18653/v1/P19-1078](https://doi.org/10.18653/v1/P19-1078) | conference paper | VERIFIED | Dialogue-state tracking and joint goal accuracy on MultiWOZ (five domains, no language switches) |
| 14 | K. Bhogale et al. | Vistaar: Diverse Benchmarks and Training Sets for Indian Language ASR | Interspeech 2023 | [ISCA archive](https://www.isca-archive.org/interspeech_2023/bhogale23_interspeech.html); [arXiv:2305.15386](https://arxiv.org/abs/2305.15386) | conference paper | VERIFIED | 59 Indian-language ASR benchmarks; fine-tuned Whisper had the lowest WER on 39 of 59 |
| 15 | R. Errattahi, A. El Hannani, H. Ouahmane | Automatic Speech Recognition Errors Detection and Correction: A Review | Procedia Computer Science 128, pp. 32–37, 2018 | [doi:10.1016/j.procs.2018.03.005](https://doi.org/10.1016/j.procs.2018.03.005) | journal (open access) | VERIFIED (via Crossref + Semantic Scholar; one manual click recommended) | ASR errors remain a main obstacle; detecting and correcting them is its own research area |
| 16 | S. Y. Feng et al. | A Survey of Data Augmentation Approaches for NLP | Findings of ACL-IJCNLP 2021, pp. 968–988 | [doi:10.18653/v1/2021.findings-acl.84](https://doi.org/10.18653/v1/2021.findings-acl.84) | survey | VERIFIED | Rule-based augmentation is easy to implement (p. 2); low-resource use (§4.1); label-wise token replacement for tagging (§5.3) |
| 17 | A. Ramanathan, D. D. Rao | A Lightweight Stemmer for Hindi | EACL 2003 Workshop on Computational Linguistics for South Asian Languages, Budapest | [archived PDF (Internet Archive, 2004-08-07)](https://web.archive.org/web/20040807183324/http://computing.open.ac.uk/Sites/EACLSouthAsia/Papers/p6-Ramanathan.pdf) | workshop paper | VERIFIED (original hosts are dead; archive copy) | Longest-match suffix stripping used by `preprocessing/stemmers.py` |
| 18 | F. Pedregosa et al. | Scikit-learn: Machine Learning in Python | JMLR 12, pp. 2825–2830, 2011 | [jmlr.org](https://jmlr.org/papers/v12/pedregosa11a.html) | journal | VERIFIED | The dialect-ID linear SVM (scikit-learn 1.7.2) |
| 19 | Open-Meteo | Weather Forecast API documentation; Licence | web documentation, accessed 2026-11-04 | [docs](https://open-meteo.com/en/docs); [licence](https://open-meteo.com/en/licence) | official documentation | VERIFIED | Every requested variable and the WMO weather-code table; data licence CC BY 4.0 |
| 20 | J. Zobel, P. Dart | Phonetic String Matching: Lessons from Information Retrieval | SIGIR 1996, pp. 166–172 | [doi:10.1145/243199.243258](https://doi.org/10.1145/243199.243258) | conference paper | VERIFIED (via Crossref; one manual click recommended) | Phonetic keys plus edit distance for matching names by sound (speech place correction) |
| 21 | V. I. Levenshtein | Binary codes capable of correcting deletions, insertions, and reversals | Soviet Physics Doklady 10(8), pp. 707–710, 1966 (Russian original: Doklady Akademii Nauk SSSR 163(4), pp. 845–848, 1965) | [NIST DADS record](https://xlinux.nist.gov/dads/HTML/Levenshtein.html) | journal (no DOI, no open full text) | VERIFIED (bibliographic) | Edit distance used for the sound-alike limit |

## Datasets, models, services and libraries used by the code

| Resource (as used) | Organisation | Link | Version / revision | Licence and terms | Status |
|---|---|---|---|---|---|
| MASSIVE 1.1 (`weather_nlp/config.py`) | Amazon (Alexa AI) | [repo](https://github.com/alexa/massive), [tarball](https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz) | 1.1 = 1.0 + Catalan | data CC BY 4.0, code Apache-2.0 ([NOTICE.md](https://github.com/alexa/massive/blob/main/NOTICE.md)) | VERIFIED |
| Synthetic dialect data | this project (`scripts/prepare_data.py`) | — | — | derived from MASSIVE (CC BY 4.0); synthetic lexicon rewrites, **not native-speaker data** | VERIFIED (provenance statement) |
| MuRIL base | Google | [model card](https://huggingface.co/google/muril-base-cased), [revision afd9f36](https://huggingface.co/google/muril-base-cased/tree/afd9f36c7923d54e97903922ff1b260d091d202f) | `afd9f36c7923…` | Apache-2.0 | VERIFIED |
| Whisper small | OpenAI | [model card](https://huggingface.co/openai/whisper-small), [revision 973afd2](https://huggingface.co/openai/whisper-small/tree/973afd24965f72e36ca33b3055d56a652f456b4d), [code](https://github.com/openai/whisper) | `973afd24965f…` | weights Apache-2.0, code MIT | VERIFIED |
| Open-Meteo Forecast API (`tools/weather.py`) | Open-Meteo | [docs](https://open-meteo.com/en/docs), [terms](https://open-meteo.com/en/terms) | v1 | data CC BY 4.0, credit shown next to the data; free tier non-commercial, < 10,000 calls/day | VERIFIED |
| Open-Meteo Geocoding API | Open-Meteo | [docs](https://open-meteo.com/en/docs/geocoding-api) | v1 | as above | VERIFIED |
| OSRM demo server (`tools/travel.py`) | Project OSRM; map data OpenStreetMap | [policy](https://github.com/Project-OSRM/osrm-backend/wiki/Demo-server), [OSM copyright](https://www.openstreetmap.org/copyright) | — | non-commercial, ≤ 1 request/s; ODbL credit shown | VERIFIED |
| edge-tts | rany2 (GitHub) | [GitHub](https://github.com/rany2/edge-tts), [PyPI](https://pypi.org/project/edge-tts/7.3.1/) | 7.3.1 | LGPL-3.0 (one file MIT) | VERIFIED |
| Hugging Face Transformers | Hugging Face | [GitHub](https://github.com/huggingface/transformers), [PyPI](https://pypi.org/project/transformers/5.22.1/) | 5.22.1 | Apache-2.0 | VERIFIED |
| scikit-learn | scikit-learn developers | [PyPI](https://pypi.org/project/scikit-learn/1.7.2/), [LinearSVC docs](https://scikit-learn.org/1.7/modules/generated/sklearn.svm.LinearSVC.html) | 1.7.2 | BSD-3-Clause | VERIFIED |
| PyTorch and the other pins in `requirements.txt` | various | PyPI JSON API | every pinned version exists | as listed on PyPI | VERIFIED |
| Google Fonts stylesheet (`web/index.html`) | Google | CSS URL in the page | — | — | VERIFIED (resource) |

## Claims without a supporting source (flagged, not removed)

These statements remain in the project but nothing above supports them; details in REFERENCE_AUDIT.md §6.

- **Dialect lexicons** (`weather_nlp/resources/hi_dialects.json`, `ta_dialects.json`, and the README's "written from
  documented dialect features"): the documents used were never recorded. Not edited, because these files generate
  the training data.
- **MuRIL layer-6 cosine 0.48** (README): re-measured as 0.195 with our probe sentences; the figure depends on the
  probe set. The original number is kept with a caveat; the report uses the measured values.
- **Colab notebook timings** ("~15–25 min each on a T4", "~5 s per step"): unmeasured estimates; the measured CPU
  step here was 2.2 s (`models/nlu/muril_dialect_retrained/provenance.json`).
