# Railway deployment

The public site, https://weatherassistant-ai.up.railway.app, runs on Railway as one Docker service (`web`)
in project `nlp-weather-ai` (`weatherassistant.up.railway.app` was not available).

| Piece | Where |
|---|---|
| Container | `Dockerfile` (python:3.13-slim, CPU torch, `requirements-railway.txt`) |
| Start-up | `fetch_model.py`: downloads `models/nlu/muril_dialect_retrained/encoder/model.safetensors` from the Railway bucket `muril-model`, checks its sha256 (stored as object metadata), then runs `scripts/serve.py` on `$PORT` |
| Service settings | `railway.json`: one replica, app sleeping on, restart on failure (10 retries), health check `/api/health` (300 s) |
| Secrets | Railway service variables only: `MODEL_S3_ENDPOINT`, `MODEL_S3_REGION`, `MODEL_S3_BUCKET`, `MODEL_S3_URLSTYLE`, `MODEL_S3_KEY_ID`, `MODEL_S3_SECRET` |

The 950 MB encoder is not in git (`*.safetensors` is ignored) and is too large for `railway up`
(Cloudflare answers 413 above a few hundred MB), so the upload carries everything else (~26 MB).

## Deploy

```powershell
python deploy/railway/build.py $env:TEMP\railway-build
cd $env:TEMP\railway-build
railway up --service web
```

## Memory

Measured resident memory (CPU, fp32): Python + torch/transformers ≈ 0.2 GB, MuRIL ≈ 1.1 GB, dialect SVM
≈ 0.1 GB, Whisper-small ≈ 1.0 GB: about 2.4 GB in all. Each model is loaded once and shared by every
conversation. The service needs a memory limit of at least 3 GB (4 GB gives headroom); Railway's Trial
caps a service at 1 GB.

Sessions are kept in process memory: a restart or a wake from sleep starts new conversations.
