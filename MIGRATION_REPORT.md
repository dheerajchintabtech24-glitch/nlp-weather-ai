# Migration report — NLP Weather AI

**Date:** 2026-11-04 · **From:** `C:\Dev\nlp-weather-ai` · **To (canonical from now on):**
`C:\College\Subjects\sem 5\Natural Language Processing\Weather AI Assistant`

The whole working copy was copied with its Git repository, uncommitted and untracked work, and gitignored
essentials (models, data, experiments, reports). It was **not** re-cloned from GitHub. Nothing was committed, pushed
or merged. The old folder is kept unchanged as the rollback copy, and the independent backup
`C:\Users\darsh\Backups\nlp-weather-ai\2026-11-03_205322` is untouched.

## What was copied

| Part | Files | Bytes |
|---|---|---|
| Project tree: `.git`, code, web UI, scripts, launchers, tests, `models/` (MuRIL retrained, dialect SVM, …), `data/`, `experiments/`, `reports/`, `audit/`, `logs/`, `.cache/`, hidden files | 562 | 5,062,454,107 (4.71 GiB) |
| Hugging Face cache → `models/hf_cache/hub/` (copied from `~/.cache/huggingface/hub`, which was left in place): Whisper small `973afd2` (13 files) and MuRIL base `afd9f36` (6 files) | 19 | 1,928,011,750 |
| **Total copied** | **581** | **6,990,465,857 (6.51 GiB)** |

Copy method: `robocopy /E /COPY:DAT /DCOPY:DAT` (contents, attributes and timestamps; exit code 1 = files copied, no
failures; 0 files skipped or failed).

**Intentionally excluded:** `__pycache__/` and `.pytest_cache/` — 38 files, 0.2 MiB. They are regenerated
automatically and embed the old absolute source paths. (Since the restart the new server has regenerated 34 of
them with the new paths.)

## Verification

| Check | Result |
|---|---|
| Per-file comparison (SHA-256 and size) of all 562 project files, old vs new | **562/562 identical**; nothing missing, nothing extra |
| Directory structure | identical (same 107 directories apart from the excluded caches) |
| Hugging Face cache copy vs `~/.cache/huggingface/hub` | 19/19 files identical |
| MuRIL `muril_dialect_retrained`: 7 files vs `provenance.json` `files_sha256` | **7/7 match** (`encoder/model.safetensors` `0adfb875…`) |
| Model, data and report files vs the 2026-11-03 backup `MANIFEST.sha256` | **75/75 match** |
| Dialect SVM `models/dialect_id/svm.joblib` | `e28da537b81213bb…4c024f8` ✔ |
| Whisper small `model.safetensors` | `1d773488…ae9ca596b` ✔ (966,995,080 B); `refs/main` → `973afd24965f…` (needed for offline loading) |
| MuRIL base `pytorch_model.bin` | `e65e3b7a…f8f398e6cb1a111a0de0c95f` ✔ |
| Git | branch `main`, HEAD `d733fd1`; `git status --porcelain` identical (60 entries); `git diff` identical; untracked files identical; no stash; sparse checkout and the blobless promisor remote preserved; `fsck --connectivity-only` same as the old copy; no `alternates`, worktree links or absolute paths inside `.git` |
| Offline loading from the new folder, all network connections blocked | MuRIL `TransformerNLU` (237,556,224 parameters) + `DialectIdentifier` + Whisper small all loaded from the new folder (`HF_HUB_OFFLINE=1`, `HF_HUB_CACHE=models\hf_cache\hub`) |

## Path and configuration changes

| File | Change |
|---|---|
| `scripts/run_website.cmd` (primary launcher) | every `set` quoted (paths with spaces); `HF_HUB_CACHE` set to `models\hf_cache\hub` when that folder exists (otherwise the normal user cache); Whisper made explicit (`--asr openai/whisper-small`); prints the folder and speech model. Paths remain relative to the launcher (`cd /d "%~dp0.."`), so it runs from any folder. |
| `.git/info/exclude` (local only, not versioned) | `models/hf_cache/` added, so the copied cache does not show as untracked and `git status` matches the old copy exactly. `.gitignore` is unchanged. |
| `README.md` | launcher path, log path, "without the launcher" steps, and the Whisper / MuRIL-base cache instructions now use the new folder and the project-local cache. |
| `REFERENCE_AUDIT.md` | the re-run commands now `cd` to the new folder. |
| `audit/speech_suite.py` | finds the repository from its own location instead of `C:\Dev\nlp-weather-ai`. |
| `C:\Users\darsh\run-weather.cmd`, `run-weather-staging.cmd` (outside the repo) | call the new launcher (ports 7860 and 7861). |
| `C:\Users\darsh\.claude\launch.json` (outside the repo) | removed the obsolete `weather-staging-mic` entry, which started a scratch staging copy whose models were junctions into `C:\Dev`. |

Launcher tested from PowerShell (`& "<new folder>\scripts\run_website.cmd"`), from CMD, and through the user
wrapper, each started from an unrelated folder: exit code 0, correct folder, model, speech model, URL and log path.

## Restart and functional checks

- The old server (`C:\Dev`, port 7860) and the staging server were stopped; no listener or `serve.py` process was
  left. Staging (7861) was started from the new launcher first and passed everything below before 7860 was switched.
- **Live 7860** now runs from the new folder (`scripts\serve.py --nlu muril_dialect_retrained --asr
  openai/whisper-small`; log `logs\serve-7860.log` in the new folder).
- **`/api/health`:** `ok: true`, `nlu: muril_dialect_retrained`, `nlu_requested: muril_dialect_retrained`,
  `nlu_fallback: null`, `dialect_id: true`, `asr: true`, `asr_model: openai/whisper-small`.
- **Tests:** `pytest tests` → **19/19 passed**.
- **Spoken-question suite** (`audit/speech_suite.py`: edge-tts audio → Whisper → NLU with `speech: true`, sound-alike
  correction, unknown places, ambiguity → clarify buttons, typed queries, follow-ups): **26/26 on 7861 and 26/26 on
  7860** (`audit/evidence/suite_7860_migrated.txt`), identical to before the migration.
- **Browser, http://127.0.0.1:7860:** page, styles and script load; NLU pill shows `muril_dialect_retrained`;
  typed Tamil question → live Open-Meteo answer for Chennai; microphone path (simulated microphone playing a Hindi
  recording) → `/api/transcribe` → `/api/ask` → reply with "Speech correction: heard “बंगलुरू” → Bengaluru"
  (the transcript itself unchanged) → `/api/speak` reply audio; all project requests 200; Open-Meteo / OSRM /
  OpenStreetMap credit links present.
- **Links re-checked from the new folder** (`REFERENCES.md`, `README.md`, `web/index.html`, `config.py`,
  `tools/weather.py`; `audit/evidence/links_migrated.json` + `links_migrated_recheck.txt`): 52 URLs, all open the
  intended source. The only non-200 results are the known ones: ACM's bot check on the Zobel & Dart DOI (403,
  verified via Crossref), the two Google Fonts `preconnect` origins (404 by design), and the geocoding endpoint
  without a query (400). Six ACL DOIs dropped the connection during the burst and returned 200 on a slow re-check.
- **Observed, not changed:** typed `சென்னையில` (colloquial, no final pulli) is answered "place not found", while
  `சென்னையில்` works. The typed path has no sound-alike matching by design; the code is identical to the old copy.

## Remaining references to the old folder

- **None in code, launchers or configuration.**
- `reports/nlu_eval_weather_retrained.json`, `nlu_eval_weather_retrained_current.json`, `nlu_eval_all_retrained.json`
  record the command line of the original benchmark runs, which contains `C:\Dev\…`. They are historical records
  and were not changed (benchmark results must not change). Nothing reads those paths.
- `C:\Dev\nlp-weather-ai` itself: unchanged since the copy except one line its own server appended to
  `logs\serve-7860.log` while it was being stopped (`10:45:43 POST /api/cancel`). Its Git state is unchanged
  (`d733fd1`, 60 status entries).

## Rollback

Point `C:\Users\darsh\run-weather.cmd` back at `C:\Dev\nlp-weather-ai\scripts\run_website.cmd` (or run that file
directly) and restart; the old copy still uses `~/.cache/huggingface/hub`, which was not moved. Remove
`C:\Dev\nlp-weather-ai` only when you decide the new folder has been in use long enough.
