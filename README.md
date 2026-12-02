# Context-Aware, Dialect-Robust Weather Assistant for English, Hindi and Tamil

Implementation of the project described in *Context-Aware NLP-Based Weather AI Assistant for
Low-Resource Indian Languages* extended with **regional dialect support**
for Hindi (Bhojpuri-influenced, Haryanvi, Bambaiya) and Tamil (Chennai, Kongu, Madurai, Nellai).

**Live:** https://weatherassistant-ai.up.railway.app (Railway; sleeps when idle, so the first request after a
quiet spell takes about a minute). Deployment files and notes: [deploy/railway](deploy/railway/README.md).

```
speech (Whisper, optional)
  -> Unicode normalisation + script language ID                      preprocessing/
  -> dialect identification (char n-gram SVM)                        dialect/identifier.py
  -> joint intent + slot model (MuRIL fine-tuned on MASSIVE + dialect data)   nlu/
  -> canonicalisation: Tamil stemming + gazetteer, dates, descriptors  dialogue/canonicalize.py
  -> language-independent conversation state with carry-over          dialogue/state.py
  -> tool router -> Open-Meteo live weather                            tools/
  -> grounded response in the requested language (en / hi / ta)       nlg/responder.py
```

Dialect→standard rewriting (`dialect/normalizer.py`) is **off by default**. With `muril_dialect`
it does not improve weather frame accuracy; use `--normalize` only as an ablation (or with
`muril_std`). The char seq2seq normaliser is an optional experiment, not part of the main path.

The input language, the dialect and the reply language are independent: you can ask in Kongu Tamil,
follow up in Hindi and get the answer in English, and the state (intent, place, date, descriptor)
survives every switch because it only contains language-independent symbols.

## Where each part of the report is implemented

The original project report's numbered references ([1]–[13]) are not resolvable from this repository (its
bibliography is not included), so each row now links to a verified source instead; rows that describe our
own design point to the test that checks it. Every link is verified in [REFERENCE_AUDIT.md](REFERENCE_AUDIT.md).

| Report (Sec. II-F) | Code |
|---|---|
| Pretrained multilingual speech recognition — Whisper ([Radford et al., ICML 2023](https://proceedings.mlr.press/v202/radford23a.html); model [openai/whisper-small](https://huggingface.co/openai/whisper-small)) | `weather_nlp/asr.py` (Whisper via transformers; `/audio` in chat) |
| Language-aware preprocessing, Indic morphology instead of English stemmers — Hindi light stemmer of [Ramanathan & Rao, 2003 (archived PDF)](https://web.archive.org/web/20040807183324/http://computing.open.ac.uk/Sites/EACLSouthAsia/Papers/p6-Ramanathan.pdf) | `preprocessing/text.py` (NFC, nukta/chandrabindu folding), `preprocessing/langid.py`, `preprocessing/stemmers.py` (Tamil analysis-by-lookup stemmer, Hindi light stemmer) |
| Multilingual encoder — MuRIL ([Khanuja et al., 2021](https://arxiv.org/abs/2103.10730); model [google/muril-base-cased](https://huggingface.co/google/muril-base-cased)) — fine-tuned on MASSIVE hi/ta/en ([FitzGerald et al., ACL 2023](https://aclanthology.org/2023.acl-long.235/)) for joint intent + slots | `nlu/model.py`, `nlu/train.py`, `scripts/train_nlu.py` |
| Conversation-state manager with shared intent symbol and canonical entities | `dialogue/canonicalize.py`, `dialogue/state.py` |
| Tool router depending only on language-independent symbols, grounded answer (our design; checked by `tests/test_core.py::test_grounded_responses_all_languages`) | `tools/router.py`, `tools/weather.py` |
| Rendering in the requested language (our design; same test) | `nlg/responder.py` (grounded templates; every value comes from the API payload) |
| Evaluation: cross-lingual follow-ups vs. same-language control | `evaluation/followup.py`, `scripts/evaluate_context.py` |

**Dialect extension (new):**

| Component | Code |
|---|---|
| Dialect lexicons (phrase / word maps, Tamil suffix rules, discourse particles) | `resources/hi_dialects.json`, `resources/ta_dialects.json` |
| Slot-preserving dialect augmentation of MASSIVE | `dialect/augment.py`, `scripts/prepare_data.py` |
| Dialect identification: char n-gram TF-IDF + SVM / LogReg / NB | `dialect/identifier.py`, `scripts/train_dialect_id.py` |
| Optional lexicon normaliser (ablation / for `muril_std`; gated by dialect ID) | `dialect/normalizer.py`, `chat.py --normalize` |
| Optional char BiGRU+attention seq2seq normaliser (experiment, not used in chat) | `dialect/seq2seq.py`, `scripts/train_normalizer.py` |
| Optional multi-task dialect head on the NLU encoder | `train_nlu.py --dialect-head` |
| Gazetteer with historic/colloquial names (Madras, Kovai, Nellai, Banaras, ...) | `resources/gazetteer.json` |
| Dialect forms in the canonical lexicon (काल्ह, बरखा, मींह, இன்னிக்கு, ஜில்லுனு, ...) | `resources/canonical.json` |

## Setup

```powershell
pip install -r requirements.txt
python scripts/download_data.py      # MASSIVE 1.1 (CC BY 4.0, see Sources and licences) -> data/raw
python scripts/prepare_data.py       # BIO conversion + dialect data -> data/processed
python -m pytest -q tests
```

`requirements.txt` pins the versions the deployed models were built and verified with (below; only the
optional `sacrebleu` is unpinned because it was never installed there). The MuRIL folders were saved by
transformers 5.x (5.5.4 original, 5.22.1 retrained) and the dialect SVM is a scikit-learn 1.7.2 pickle,
so keep these versions together. A fresh virtual environment installs it cleanly on Windows / Python 3.13
and loads the deployed model offline. On Linux, `torch==2.11.0` from PyPI is the CUDA build (large); use
the PyTorch CPU index there if no GPU is needed.

| Package | Tested | | Package | Tested |
|---|---|---|---|---|
| Python | 3.13.7 | | scikit-learn | 1.7.2 |
| torch | 2.11.0+cpu | | numpy | 2.3.4 |
| transformers | 5.22.1 | | joblib | 1.5.2 |
| tokenizers | 0.23.3 | | requests | 2.34.2 |
| safetensors | 0.8.0 | | pytest | 9.0.2 |
| huggingface_hub | 2.4.0 | | edge-tts (optional) | 7.3.1 |


## Training

```powershell
python scripts/train_dialect_id.py                                     # ~2 min, CPU
python scripts/train_nlu.py --name muril_dialect                       # main model (use this in chat)
python scripts/train_nlu.py --name muril_std --no-dialects             # ablation baseline
# optional experiments:
python scripts/train_nlu.py --name xlmr_dialect --encoder xlm-roberta-base
python scripts/train_nlu.py --name muril_multitask --dialect-head
python scripts/train_normalizer.py --epochs 10                         # seq2seq normaliser (not needed for chat)
```

On a laptop CPU a MuRIL step takes ~3.5 s (with `--freeze-embeddings`), so the full NLU runs
(~60k sentences x 3 epochs) take hours; use `notebooks/train_on_colab.ipynb` (T4 GPU, ~20 min per
model). The local models in this repo were trained with
`--max-per-file 800 --max-dev-per-file 100 --epochs 3 --freeze-embeddings` (keeps every weather
sentence, subsamples the other intents; the dev cap reproduces the logged 1 251-sentence dev set);
the standard-only baseline gets the same number of sentences and updates
(`--no-dialects --max-per-file 2667`).

### Retrained MuRIL (`muril_dialect_retrained`)

The fine-tuned encoder weights of `muril_dialect` (`encoder/model.safetensors`, ~950 MB) were never
pushed (`*.safetensors` is git-ignored), so the model was retrained with the original recipe:

```powershell
# base checkpoint, once (~953 MB): google/muril-base-cased @ afd9f36c7923d54e97903922ff1b260d091d202f
#   pytorch_model.bin sha256 e65e3b7aaa3ce16d23fc4218783efd0417880655f8f398e6cb1a111a0de0c95f
$env:HF_HUB_OFFLINE = "1"   # train from the verified local cache
python scripts/train_nlu.py --name muril_dialect_retrained --max-per-file 800 --max-dev-per-file 100 `
    --epochs 3 --freeze-embeddings --dialect-dir data/processed/dialect_original `
    --checkpoint-dir experiments/muril_retrain/checkpoints
```

- **Data:** MASSIVE 1.1 en/hi/ta (`data/processed/massive`) plus the *original* synthetic dialect files,
  i.e. `data/processed/dialect` as of commit `d733fd1`, extracted to `data/processed/dialect_original`
  (the deployed `data/processed/dialect` now holds the expanded, filtered rewrites). 8 000 train /
  1 251 dev sentences, 60 intents, 101 slot tags — identical to the original run.
- **Architecture/method:** unchanged code path — `BertModel` + `layer_mix` (13-layer softmax mix +
  LayerNorm), intent and BIO-slot heads, frozen word embeddings, AdamW lr 3e-5 / heads 1e-3, batch 32,
  seed 13, best epoch by dev (intent + slot F1) / 2.
- **Run:** 29 min on an AMD Ryzen 7 7735U CPU (2.2 s/step, 750 steps), peak 3.35 GB RAM, ~3.8 GB disk
  for the model plus three epoch checkpoints. Best dev epoch 2 (intent 97.9, slot F1 80.7); the original
  run's best was epoch 3 (98.0 / 80.7).
- **Recorded:** `meta.json` (command, data folder, base revision, torch/transformers versions),
  `train_log.json` (rewritten every epoch), `provenance.json` (checksums of every file, timing, resources).
- **New options:** `train_nlu.py --dialect-dir` (read dialect files from another folder) and
  `--checkpoint-dir` (save `epoch_N` after every epoch); `evaluate_nlu.py --dialect-dir`;
  `evaluate_context.py --tag` (write `context_eval_<tag>.*` instead of overwriting `context_eval.*`).

**MuRIL final-layer degeneracy.** The released `google/muril-base-cased` checkpoint has a final
LayerNorm gain of ~0.015, so its `last_hidden_state` vectors are tiny (mean |h| ~0.005) and nearly
identical across tokens (mean pairwise cosine 0.98 at layer 12 vs 0.48 at layer 6). A head on the
last layer barely learns slot tagging (0% slot-token accuracy after 40 steps when overfitting 32
sentences). The NLU therefore reads a learned softmax-weighted mix of all layers followed by
LayerNorm (`layer_mix`, on by default), which reaches 100% on the same test in 16 steps.
Re-measured on 2026-11-04 (`audit/muril_layernorm.py`, revision `afd9f36`): gain 0.0151, mean |h| 0.0048 at
layer 12 and mean pairwise cosine 0.971 at layer 12 reproduce; the layer-6 cosine depends on the probe
sentences (0.195 on our 66-token probe, not 0.48), so only the layer-12 ≫ layer-6 contrast is general.

## Evaluation

```powershell
python scripts/evaluate_nlu.py --models rules muril_std muril_dialect               # main weather numbers
python scripts/evaluate_nlu.py --models rules muril_std muril_dialect --normalize   # +norm ablation columns
python scripts/evaluate_nlu.py --models muril_dialect --scope all                   # all 60 MASSIVE intents
python scripts/evaluate_context.py --models rules muril_dialect                     # follow-up benchmark
```

Retrained model, on the same test data as the original benchmarks (reports get a `retrained` tag, so
the original reports are kept):

```powershell
python scripts/evaluate_nlu.py --models rules muril_dialect_retrained --dialect-dir data/processed/dialect_original --tag retrained
python scripts/evaluate_nlu.py --models muril_dialect_retrained --scope all --dialect-dir data/processed/dialect_original --tag retrained
python scripts/evaluate_nlu.py --models rules muril_dialect_retrained --tag retrained_current   # deployed dialect split
python scripts/evaluate_context.py --models rules muril_dialect_retrained --tag retrained
```

Results are written to `reports/` as Markdown and JSON.

## Presentation UI

Start the deployed site on Windows (double-click it, or run it from a terminal); it is ready in
~20–30 s, then open http://127.0.0.1:7860:

```powershell
& "C:\College\Subjects\sem 5\Natural Language Processing\Weather AI Assistant\scripts\run_website.cmd"
```

(In CMD, the same quoted path without `&`. The launcher changes to its own repository folder first, so it
works from any folder and with spaces in the path.) It selects `muril_dialect_retrained` and
`openai/whisper-small` explicitly, sets `HF_HUB_OFFLINE=1` (no Hugging Face access) and, when
`models\hf_cache\hub` exists, `HF_HUB_CACHE` to that project-local cache (see *Speech input* below), prints
the folder, models, URL and log file, and
passes `--log-file logs\serve-<port>.log` so everything shown in the console is also appended, with
timestamps, to `logs\serve-7860.log` in the repository. When loading finishes the console shows a
`READY … NLU=<loaded> (requested <name>, no fallback | FALLBACK to rules: <reason>)` line. Stop it with
Ctrl+C or by closing the window. Nothing starts the site automatically after a reboot.

```powershell
$env:WEATHER_PORT = "7861"; scripts\run_website.cmd   # another port; log in logs\serve-7861.log
scripts\run_website.cmd --nlu rules                     # rollback: rule NLU (same UI, dialect ID and replies)
scripts\run_website.cmd --nlu muril_dialect             # original weights, once model.safetensors is restored
```

Without the launcher: `cd` to the repository, `$env:HF_HUB_OFFLINE = "1"`,
`$env:HF_HUB_CACHE = "$PWD\models\hf_cache\hub"`, then
`python scripts/serve.py --nlu muril_dialect_retrained [--log-file logs\serve-7860.log] [--offline]`
(`--offline` uses mock weather when there is no internet).

Check what is serving with `http://127.0.0.1:7860/api/health`: `nlu` is the NLU actually loaded,
`nlu_requested` what `--nlu` asked for, and `nlu_fallback` the reason when they differ (null otherwise).
The server binds the port before loading the model and answers `ok: false` until loading is done.
Only one server can hold a port: on Windows the socket is bound exclusively, so a second start on a busy
port stops (about 20 s in, after the imports) with `ERROR: cannot listen on http://127.0.0.1:7860 …
Another server (or program) is already using this port` and exit code 2.

**Model loading.** `--nlu` names a folder under `models/nlu/` that holds `encoder/` (`config.json`,
`tokenizer.json`, `tokenizer_config.json`, `model.safetensors`), `heads.pt` and `meta.json`
(`muril_dialect_retrained` also has `train_log.json` and `provenance.json` with every file's sha256).
The weights are git-ignored, so a fresh clone has only the small files; if the folder or its weights
are missing, or loading fails, the server prints `WARNING: … falling back to rules`, keeps serving with
the rule NLU and reports it in `/api/health`. Loading is fully local: in a check with all network
connections blocked, `muril_dialect_retrained` and the dialect SVM loaded with zero connection attempts,
even without `HF_HUB_OFFLINE`. The internet is still used at run time for Open-Meteo weather and for
edge-tts speech (the browser's own voice is used if that fails); `--offline` replaces the weather with
a mock. Retraining offline needs the base checkpoint in the Hugging Face cache
(`models/hf_cache/hub/models--google--muril-base-cased`, 953 MB, or the same folder under
`~/.cache/huggingface/hub` when `HF_HUB_CACHE` is not set). The UI's NLU pill and the info
panel show the loaded model and its benchmark numbers. Serving MuRIL adds ~1.3 GB of RAM.

**Restoring the original model.** If the original `muril_dialect` weights become available, copy the
file to `models/nlu/muril_dialect/encoder/model.safetensors` (nothing else in that folder needs to
change), verify it reproduces the original report — `python scripts/evaluate_nlu.py --models
muril_dialect --dialect-dir data/processed/dialect_original --tag original_check` should give intent
97.2 / span F1 81.8 / canon F1 95.8 / frame acc 88.7 — and start the site with `--nlu muril_dialect`.

The browser UI (**NLP Weather AI**) is a simple chat: type or use the mic in English, Hindi or
Tamil, see language / dialect / slots / weather on the side, and hear the reply. The written reply
can still use another language. **Speak in the question's language** reads a spoken form of the
answer (numbers as words, then dialect wording from the existing lexicons) with an English, Hindi
or Tamil neural voice. The voice follows the question language, not the dialect: Kongu or Bhojpuri
changes the words, not the speaker.

**Dialect-controlled replies.** When the reply is in the question's language and dialect ID is
confident (≥ 0.45), the written reply is rewritten into the dialect you spoke (`speech_text.rewrite`:
lexicon transfer, longest phrase first, numbers untouched). Each Hindi or Tamil reply has a
*Reply dialect* row to regenerate it in any other dialect of that language (`/api/restyle`, no NLU
re-run, no state change); the substitutions made are listed under the reply.

**Speech input.** Tap the mic, speak, tap again to send (or hold it and release). With Whisper loaded
(the pill shows `whisper-small`), the page records 16 kHz mono WAV and `/api/transcribe` runs Whisper on
the server, then the text goes through the same NLU as typed input. The launcher is offline, so Whisper
must already be in the project-local cache (`models/hf_cache/hub/models--openai--whisper-small`,
revision `973afd2`, 926 MB, +~1 GB RAM; kept out of git by `.git/info/exclude`). Fetch it once with internet,
from the repository folder; `revision="main"` matters, because it writes `refs/main`, which the offline load needs:

```powershell
python -c "from huggingface_hub import snapshot_download as s; s('openai/whisper-small', revision='main', cache_dir='models/hf_cache/hub', allow_patterns=['*.json','*.txt','model.safetensors'])"
```

If Whisper is not cached, the server logs `ASR openai/whisper-small failed …` and the page falls back to
the browser's own speech recognition (pill `browser mic`; Chrome sends the audio to Google, so it needs
internet, and *Mic: auto* listens as Indian English there). Claude's built-in browser pane blocks the
microphone entirely; use Chrome or Edge.

**Spoken place names.** Whisper-small writes city names by ear (भंगलुरू, मुमबाई, பெங்கலோருவில்,
மதுரியில், Bangaluru). For speech only (`/api/ask` with `"speech": true`, sent by the mic; `/audio` in
chat), a place span that MuRIL tagged but the gazetteer misses is matched by sound against the
gazetteer's English, Hindi and Tamil forms of the same script (`Gazetteer.sounds_like`):
- sound key: aspirated = plain, long = short vowels, Tamil ள/ழ/ல, ண/ந/ன, ற/ர merged, Tamil case endings
  stripped; Latin: bh/dh/th… = b/d/t…, ee = i, oo = u, w = v, doubled letters single;
- at most 1 edit for 5–8 sounds, 2 for 9+, exact match below 5 (இந்து never becomes Indore);
- equally close cities are ranked by consonant edits (vowels vary most: Bangaluru is Bengaluru, not
  Mangaluru), then by the Tamil glide (-யில் after i/e/ai, -வில் after u/o/ā: மதுரியில் is Madurai);
- a tie that is still left is not guessed: the reply asks (“'மதுறிக்கு' … மதுரை அல்லது மதுரா?”) with a
  *Which city?* button per option. A button re-sends the same transcript with `"place_choice"`, so the
  date and weather words of the question are kept; saying or typing the city as a follow-up works too.

The transcript is never edited: the user bubble shows exactly what Whisper wrote, MuRIL reads that text,
and only the canonical place handed to the dialogue state and the weather lookup changes. The change is
recorded separately in the `/api/ask` reply (`speech_place`: `{"status": "corrected", "heard", "canonical"}`
or `{"status": "clarify", "heard", "options"}`), shown under the reply (*Speech correction: heard “X” →
City*), noted in the trace's *Canonical form* line and logged as `speech place: … transcript='…'`.
Typed text and every benchmark use the exact lookup only: 10,365 typed turns (MASSIVE en/hi/ta weather
and other test sentences, dialect test sets, all 4,500 follow-up pairs, typed misspellings) give
byte-identical answers, states and tool results before and after this change.

Measured: of the 1,320 typed MASSIVE/dialect place mentions (en/hi/ta) the gazetteer misses, it picked a
city for 18, all correct spelling variants (ஹைதராபாத்துல, इलाहबाद, pondichery, கோயம்பத்தூரில்…), none wrong;
unknown names (गोंडोर, Qwertyuiopville, சிதம்பரத்தில், झुमरीतलैया, Paris) stay unmapped. With edge-tts speech,
13 of 16 spoken questions got the right city (7 before). Misses are names Whisper splits or clips so
MuRIL tags no place (हेद्रा बाद, उने, திருணல் வேலியில்); with no place tagged, the existing default-city
fallback answers, as for typed text.

## Chat

Models in `models/`: `muril_dialect_retrained` (default), dialect ID. No normaliser needed.

```powershell
python scripts/chat.py                                # muril_dialect_retrained, live Open-Meteo
python scripts/chat.py --offline --demo              # offline scripted demo (no internet)
python scripts/chat.py --nlu muril_std --normalize    # ablation: standard NLU + lexicon rewrite
python scripts/chat.py --nlu rules --offline --demo   # rule baseline, no transformer
```

Inside the chat: `/lang ta` (reply language), `/audio file.wav`, `/state`, `/debug`, `/reset`.

## Adding real dialect data (important)

The dialect training/test data is **synthetic**: MASSIVE sentences rewritten with the seed lexicons.
It is not native-speaker data. The lexicons were written from documented dialect features and must be
checked by native speakers; the documents used were not recorded, so this claim is unreferenced (see
REFERENCE_AUDIT.md).
Synthetic test sets also over-estimate performance, because train and test share the same rewrite
rules. To report credible dialect numbers:

1. Have speakers from each region rewrite standard weather sentences in their dialect, keeping the
   slot brackets, in `data/dialect/collected/*.csv` (columns as in `TEMPLATE.csv`:
   `lang,dialect,annot_utt,intent,standard_annot_utt,region,annotator`).
2. Have a second annotator label a subset and report agreement (Cohen's kappa).
3. Re-run `prepare_data.py`; the collected rows become a separate `(real)` test group in every
   evaluation table and are never used for training.

## Results

Local CPU training (i7-1355U, 16 GB RAM, no GPU). Dialect ID and the two NLU models are
trained. The tables below for `muril_dialect` / `muril_std` are the **original benchmark** reports.
Their encoder weights are not in the repository, so the website now runs `muril_dialect_retrained`
(see *Retrained MuRIL vs the original benchmarks*), still **without** dialect→standard normalisation.
Full tables live in `reports/`. Dialect numbers are **synthetic** (see above) and over-estimate
real dialect performance.

### Dialect identification

Char n-gram TF-IDF (`char_wb` 1–5 + word 1–2) restricted to the script-detected language.

| Classifier | Lexicons / test split | Macro-F1 | Accuracy |
|---|---|---|---|
| **SVM (linear), deployed** | expanded, n = 5669 | **0.913** | **0.913** |
| SVM (linear), previous | earlier, n = 5686 | 0.923 | 0.922 |
| Logistic regression | earlier, n = 5686 | 0.923 | 0.922 |
| Naive Bayes | earlier, n = 5686 | 0.850 | 0.850 |

The deployed SVM is trained on rewrites from the expanded lexicons. `prepare_data.py` drops rewrites
whose only change is a generic function word standard Hindi also uses (Bhojpuri की/का/को → के,
Bambaiya की → का), since those read as standard Hindi. Compared on identical inputs, it scores
0.913 vs 0.898 for the previous SVM on the expanded split and 0.911 vs 0.920 on the earlier split.
At the 0.45 reply gate, both give a standard question a dialect reply 0.9% of the time.
Hindi dialects score 0.95–0.99 F1. The main error is still Chennai ↔ Madurai (Chennai F1 0.78,
Madurai F1 0.79). Saved to `models/dialect_id/`; LogReg and NB were not retrained.

### Weather NLU (MASSIVE weather + dialect test, n = 1543)

Both MuRIL models: 3 epochs, ~8 000 train sentences, `--freeze-embeddings`, `layer_mix`.
`muril_dialect` is trained on standard + 7 dialect varieties; `muril_std` is the matched-budget
standard-only ablation. Surface slot F1 is omitted after normalisation because the gold tags still
use dialect forms; `canon_f1` / `frame_acc` are the task-level scores.

| System | Intent | Span F1 | Canon F1 | Frame acc |
|---|---|---|---|---|
| rules | 86.7 | 67.8 | 87.3 | 64.3 |
| muril_std | 93.3 | 76.3 | 92.7 | 79.8 |
| muril_std + lexicon-norm | 95.1 | — | 94.5 | 84.1 |
| **muril_dialect** | **97.2** | **81.8** | **95.8** | **88.7** |
| muril_dialect + lexicon-norm | 96.9 | — | 95.8 | 88.7 |

Dialect training closes the Haryanvi gap that the standard-only model leaves (intent 84.6 → 98.1)
and lifts the Tamil dialects by 4.5–6.6 span-F1 points (Chennai 6.2, Kongu 4.9, Madurai 4.5, Nellai 6.6). Lexicon normalisation helps `muril_std` on
Hindi (frame acc 74.1 → 86.6) and **does not help `muril_dialect`**, which already saw the dialect
forms — so chat defaults to `normalize=off`. Oracle dialect vs predicted dialect differs by < 0.5 points.

### All 60 MASSIVE intents (n = 12 859)

`muril_std` beats `muril_dialect` here (intent 79.7 vs 71.9) because weather sentences are always
kept when subsampling, so the dialect run spends a larger share of its 8 000 examples on weather
and sees fewer of the other 59 intents. Use `muril_dialect` for the weather assistant; train
without `--max-per-file` (or on GPU via `notebooks/train_on_colab.ipynb`) if you need the full
MASSIVE label set.

### Cross-lingual / cross-dialect follow-ups (n = 4 500)

Two-turn conversations: MASSIVE weather turn 1, then a follow-up in every (lang, dialect) pair.
Joint goal accuracy (JGA) requires the full canonical frame (intent + place + date + …) after
carry-over. Without the conversation-state manager, JGA collapses to 0–9 %.

| System | JGA | Intent | Target acc | Carry acc |
|---|---|---|---|---|
| rules | 70.7 | 86.3 | 99.6 | 84.8 |
| muril_std | 78.7 | 94.2 | 97.3 | 94.0 |
| **muril_dialect** | **83.2** | **97.0** | 97.3 | **96.7** |
| muril_dialect / oracle turn 1 | 96.6 | 99.4 | 97.3 | 99.5 |
| muril_dialect / no context | 9.2 | 28.7 | 97.3 | 31.6 |

Conditioned on the follow-up language (`muril_dialect`):

| Condition | JGA |
|---|---|
| same language, standard | 82.2 |
| cross-lingual, standard | 78.8 |
| same language, dialect | 84.3 |
| cross-lingual, dialect | 84.8 |

The remaining JGA gap vs the oracle-turn-1 upper bound (~13 points) is almost entirely turn-1
place/date errors that then poison carry-over. English follow-ups are weaker (L2=en JGA 66)
because several English templates put the date in a form the NLU has not seen as a slot.

### Retrained MuRIL vs the original benchmarks

Same test data, same scripts: on the original dialect split the rule baseline reproduces its
original row exactly (86.7 / 67.8 / 87.3 / 64.3; follow-up JGA 70.7), so the differences below come
from the model. *Original* = the published `muril_dialect` numbers; *retrained* = measured on
`muril_dialect_retrained` (`reports/*_retrained.*`).

| Weather NLU (n = 1543) | Intent | Span F1 | Canon F1 | Frame acc |
|---|---|---|---|---|
| rules | 86.7 | 67.8 | 87.3 | 64.3 |
| muril_dialect (original benchmark) | 97.2 | 81.8 | 95.8 | 88.7 |
| **muril_dialect_retrained (actual)** | **97.3** | **81.1** | **94.9** | **86.8** |

Per variety (retrained, frame acc; original in brackets): en 85.9 (88.5) · hi 87.8 (89.1) ·
Bhojpuri 87.2 (89.1) · Haryanvi 85.3 (88.5) · Bambaiya 88.8 (90.1) · ta 85.3 (87.8) ·
Chennai 87.7 (88.3) · Kongu 87.7 (89.0) · Madurai 86.7 (89.3) · Nellai 86.3 (87.6).

| Follow-ups (n = 4500) | JGA | Intent | Target acc | Carry acc |
|---|---|---|---|---|
| rules | 70.7 | 86.3 | 99.6 | 84.8 |
| muril_dialect (original benchmark) | 83.2 | 97.0 | 97.3 | 96.7 |
| **muril_dialect_retrained (actual)** | **80.7** | **95.6** | **97.3** | **94.9** |

Retrained JGA by condition: same-language standard 81.1 (82.2), cross-lingual standard 77.8 (78.8),
same-language dialect 81.6 (84.3), cross-lingual dialect 81.4 (84.8); oracle turn 1 95.2 (96.6);
no context 6.7 (9.2). All 60 MASSIVE intents: intent 68.0 (71.9), frame acc 62.0 (66.3).
On the *deployed* expanded-lexicon dialect split (`--tag retrained_current`): intent 96.4, frame acc
82.9 (rules 85.7 / 63.4).

The retrained model is within about 2.5 points of the original on every weather and follow-up
aggregate and far ahead of the rule baseline; it is not bit-identical (newer torch/transformers,
different best epoch). End-to-end through the full assistant it handled the same scripted
English/Hindi/Tamil, seven-dialect, follow-up, travel and out-of-scope conversations as the rules
path (`experiments/muril_retrain/e2e_compare.md`, local), and additionally rejects unknown places
("Gondor") instead of answering for the default city.

### Seq2seq normaliser (optional experiment)

8-epoch char BiGRU on 12k synthetic pairs. The lexicon still wins, so chat does not use this model.

| System | Exact match | CER | chrF |
|---|---|---|---|
| identity | 0.0 | 15.1 | 88.8 |
| lexicon (gold dialect) | **78.9** | **1.7** | **97.0** |
| lexicon (predicted dialect) | 77.0 | 1.9 | 96.7 |
| seq2seq (gold dialect) | 73.0 | 9.4 | 93.2 |
| seq2seq (predicted dialect) | 72.2 | 9.1 | 93.3 |

## Sources and licences

Every link below was opened and checked on 2026-11-04; evidence and status for each are in
[REFERENCE_AUDIT.md](REFERENCE_AUDIT.md), and the full verified reference list (the report's bibliography plus
everything the code uses) is [REFERENCES.md](REFERENCES.md).

| Resource (version used) | Used for | Official source | Licence / terms |
|---|---|---|---|
| MASSIVE 1.1 (en-US, hi-IN, ta-IN) | standard training and test data | paper: [FitzGerald et al., ACL 2023](https://aclanthology.org/2023.acl-long.235/); dataset: [github.com/alexa/massive](https://github.com/alexa/massive) (1.1 = 1.0 plus Catalan); download URL in `weather_nlp/config.py` | dataset CC BY 4.0, code Apache-2.0 ([NOTICE.md](https://github.com/alexa/massive/blob/main/NOTICE.md)); a localisation of SLURP ([Bastianelli et al., EMNLP 2020](https://aclanthology.org/2020.emnlp-main.588/)), and the authors ask users to cite both |
| Synthetic dialect data (`data/processed/dialect*`) | dialect training and test data | generated here by `scripts/prepare_data.py` from MASSIVE and `resources/*_dialects.json` | derived from MASSIVE (CC BY 4.0); changed by lexicon rewriting; **not** native-speaker data |
| MuRIL base, revision `afd9f36` | NLU encoder | paper: [arXiv:2103.10730](https://arxiv.org/abs/2103.10730); model: [google/muril-base-cased](https://huggingface.co/google/muril-base-cased/tree/afd9f36c7923d54e97903922ff1b260d091d202f) | Apache-2.0 (model card) |
| Whisper small, revision `973afd2` | speech recognition | paper: [Radford et al., ICML 2023](https://proceedings.mlr.press/v202/radford23a.html); model: [openai/whisper-small](https://huggingface.co/openai/whisper-small/tree/973afd24965f72e36ca33b3055d56a652f456b4d); code: [github.com/openai/whisper](https://github.com/openai/whisper) | weights Apache-2.0 (model card); code MIT |
| Open-Meteo Forecast and Geocoding APIs | weather and place lookup | [forecast docs](https://open-meteo.com/en/docs), [geocoding docs](https://open-meteo.com/en/docs/geocoding-api) | data [CC BY 4.0](https://open-meteo.com/en/licence) with a required credit link (shown in the UI); free API is [non-commercial, under 10,000 calls/day](https://open-meteo.com/en/terms) |
| OSRM demo server (`router.project-osrm.org`) | road distance for travel time | [project-osrm.org](https://project-osrm.org/); [demo server policy](https://github.com/Project-OSRM/osrm-backend/wiki/Demo-server) | non-commercial, at most 1 request/s, no guarantees; routes use OpenStreetMap data ([ODbL, credit required](https://www.openstreetmap.org/copyright); shown in the UI) |
| edge-tts 7.3.1 | neural voice for replies | [github.com/rany2/edge-tts](https://github.com/rany2/edge-tts), [PyPI](https://pypi.org/project/edge-tts/7.3.1/) | LGPL-3.0 (one file MIT); an unofficial client of Microsoft Edge's online text-to-speech service |
| Hugging Face Transformers 5.22.1 | loading MuRIL and Whisper | [github.com/huggingface/transformers](https://github.com/huggingface/transformers), [PyPI](https://pypi.org/project/transformers/5.22.1/) | Apache-2.0 |
| scikit-learn 1.7.2 | dialect SVM (`LinearSVC`, `TfidfVectorizer`) | [Pedregosa et al., JMLR 2011](https://jmlr.org/papers/v12/pedregosa11a.html); [LinearSVC docs](https://scikit-learn.org/1.7/modules/generated/sklearn.svm.LinearSVC.html) | BSD-3-Clause |
| PyTorch 2.11.0 | model runtime | [PyPI](https://pypi.org/project/torch/2.11.0/) | BSD-3-Clause |

## Caveats

- Dialect train/test data is lexicon-rewritten MASSIVE, not field recordings. Native-speaker
  collection (`data/dialect/collected/`) is the next step before claiming real dialect robustness.
- Follow-up utterances are generated from templates, not from users.
- Local NLU training froze the embedding layer and used 8 k sentences / 3 epochs. Full-data GPU
  training will move the all-intent numbers; the weather ranking is not expected to change.
- Tamil response templates never inflect place names (`X பகுதியில்`) because a morphological
  generator is out of scope.
- Open-Meteo geocoding is the fallback for places outside the ~50-city gazetteer; the rule NLU
  cannot tag those places at all.
- `muril_dialect_retrained` is weakest on short Haryanvi follow-ups ("अर रोहतक म्ह?": JGA 71.8 vs 84.4
  for the original), which it often does not tag as weather; follow-up handling still carries the
  state, so the rule baseline (70.0) is not beaten by much there.
- `muril_dialect_retrained` was trained on the original dialect rewrites, so words added later to the
  expanded lexicons are unseen: on the deployed split Chennai rewrites (வெதர், சான்ஸ், கீது …) drop to
  frame acc 54.5. Retraining on `data/processed/dialect` would fix that but changes the benchmark data.
- Romanised Hindi and Tanglish are read by lexicon, not by the model: dates (aaj, kal, parso, innaiku,
  naalai, naalaiku …), weather words (barish, garmi, thand, tapmaan, mazhai, veyil, kulir, temp) and
  follow-up words (aur, appo) are listed in `resources/canonical.json`; other spellings are not
  recognised. Romanised "kal" follows the same tense rule as कल ("kal barish hui thi" is yesterday).
- Location: a weather question with no city, or about "home", uses the browser's location when the page
  shares it; otherwise the assistant asks which city (`ask_place`). It never answers for a default city.
  Trips work the same way: with no start city said ("I'm in Delhi") and no browser location, the assistant
  asks where you are starting from (`need_origin`). There is no default location anywhere in the code.
- Conversations (sessions, `weather_nlp/sessions.py`): one per browser tab, nothing shared.
  - The server issues the ID: `POST /api/session` returns `{"session", "ttl_seconds"}`, a
    `secrets.token_urlsafe(32)` value (256 random bits). Clients send it in the `X-Session-Id` header on
    `/api/ask`, `/api/cancel`, `/api/reset` and `GET /api/state`. It never appears in a URL or in the log.
  - The page keeps the ID in a JavaScript variable only (no cookie, no storage), so every tab, every
    refresh and every duplicated tab gets a conversation of its own. A cookie would be shared by all tabs.
  - A malformed ID gets 400 `invalid_session`; an ID the server did not issue, or one that expired, gets
    410 `session_expired` and is never adopted (no session fixation). The page then starts a new
    conversation, says so in the thread, and sends the question again.
  - `/api/ask` without an ID gets a new conversation of its own and its ID in the `X-Session-Id` response
    header (old clients keep working, but never share). `/api/cancel` and `/api/state` without an ID get
    400 `session_required`. `/api/reset` ends the conversation and returns a new ID. `/api/health` never
    creates a session and reports `sessions: {active, capacity, ttl_seconds, storage}`.
  - Lifetime: a conversation expires after `--session-ttl` seconds idle (default 1800, env
    `WEATHER_SESSION_TTL`); a sweeper drops expired ones every minute. At most `--max-sessions` are kept
    (default 500, env `WEATHER_MAX_SESSIONS`); when full, the least recently used idle one is evicted, and
    if every one is busy the request gets 503 `server_busy`.
  - Concurrency: each conversation has its own lock, so two requests of one tab run one after the other;
    different tabs run in parallel. Only the MuRIL forward pass is serialised (the fast tokenizer is not
    thread-safe), and the shared geocode cache file has its own lock.
  - Storage is process memory: bounded, and lost on restart (development-grade, not durable). Surviving a
    restart needs a store the project does not have yet, e.g. a SQLite table in `.cache/`
    (session-ID hash, dialogue state as JSON, last-used time) or Redis; that is a new schema/service and
    has not been added. Without it, a restart shows the "conversation expired" note and starts fresh.
  - Not covered: rate limiting (a client creating thousands of sessions can push idle ones out), and
    the ID travels in plain text unless the site is served over HTTPS.
- A missing model folder passed to `WeatherAssistant.from_dirs` (for example `scripts/chat.py --nlu <name>`)
  now raises a visible warning before falling back to the rule NLU; `serve.py` reports it in `/api/health`.
- Follow-ups: MuRIL labels about half of short follow-ups as another intent (datetime, qa …). Once the
  conversation has had a weather turn, a turn led by a follow-up word ("and", "what about", "और",
  "அப்போ") continues it even when no slot is read, and a misread turn does not end it.
- Dates: a date span the model cuts short is widened to the longest lexicon phrase it sits in ("day after
  [tomorrow]" is +2). "The day after" / "अगले दिन" / "மறுநாள்" count from the conversation's previous date
  (today when there was none), so repeating it moves one more day.
- Places: colloquial Tamil locatives without the final ் or with -ே (மதுரையில, கோவையில, நெல்லையிலே) match
  the gazetteer; these analyses are lookup-only, so they never turn an ordinary word into a city.
- Language ID ignores city names, so "What about Delhi?" is answered in English.
- Place references: "my city", "here", "मेरे शहर में", "वहाँ", "उसी शहर", "நம்ம ஊர்ல", "அங்கே", "அதே ஊரில்" (list in
  `resources/canonical.json` → `context`) mean the city the conversation is already on, in any language. With no
  city yet they work like "home": the browser location, else the assistant asks which city. They are matched as
  whole words (இங்க is not இங்கிலாந்து) and are checked before a city lookup, so MuRIL tagging only "நம்ம" no longer
  becomes an unknown city. A reference alone does not make "वहाँ कौन है?" a weather question; English bare
  "there" is not a reference ("is there any rain"). Known gap: MuRIL labels "I am here" weather_query, so it gets
  a forecast.
- `tests/test_followups_muril.py` covers all of this: unit tests always run, the multi-turn MuRIL
  conversations are skipped (with a reason) when the git-ignored weights are absent.
- Model requirements: ~950 MB per MuRIL model on disk, ~1.3 GB RAM to serve, ~3.5 GB RAM to train on
  CPU; the base checkpoint download is ~953 MB.
- Unknown places: an extracted place the gazetteer does not know goes to Open-Meteo's geocoder, which
  answers `place_not_found` for invented names but matches any real place with that name anywhere
  (e.g. "Gondor" resolves to a real place, "Gondor Terara").
- Retraining is reproducible in data, recipe and base revision, not bit-for-bit: CPU thread scheduling
  and library versions change the weights slightly.
