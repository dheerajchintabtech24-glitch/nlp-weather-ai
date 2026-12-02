"""Assemble the Railway upload folder (outside the repo) from the working tree.

    python deploy/railway/build.py <out_dir>
    cd <out_dir> && railway up --service web

Includes the app code, web page, reports, the dialect classifier, the MuRIL folder *without* its 950 MB
encoder/model.safetensors (fetch_model.py downloads that from the Railway bucket at start-up), and the files in
this folder. Nothing secret is copied: bucket credentials live only in Railway service variables.
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = Path(sys.argv[1]).resolve()
if REPO in OUT.parents or OUT == REPO:
    sys.exit("build outside the repository")
if OUT.exists():
    shutil.rmtree(OUT)

picked = []
for pattern in ("weather_nlp/**/*.py", "weather_nlp/resources/**/*", "web/*", "reports/**/*",
                "models/nlu/muril_dialect_retrained/**/*", "models/dialect_id/svm.joblib"):
    picked += [p for p in REPO.glob(pattern) if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".safetensors"]
picked += [REPO / "scripts/serve.py", REPO / "scripts/_bootstrap.py"]
for p in sorted(set(picked)):
    dst = OUT / p.relative_to(REPO)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(p, dst)
for name in ("Dockerfile", "railway.json", "requirements-railway.txt", "fetch_model.py"):
    shutil.copy2(HERE / name, OUT / name)
(OUT / "models/nlu/muril_dialect_retrained/encoder").mkdir(parents=True, exist_ok=True)
size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
print(f"{sum(1 for f in OUT.rglob('*') if f.is_file())} files, {size / 1e6:.1f} MB in {OUT}")
