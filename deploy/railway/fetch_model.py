"""Railway container start-up: fetch the trained MuRIL weights from the Railway bucket (the 950 MB file is
too large for `railway up` and is not in git), check them against the sha256 stored with the object, then
start the website on $PORT.

Bucket settings come from service variables (never from files): MODEL_S3_ENDPOINT, MODEL_S3_REGION,
MODEL_S3_BUCKET, MODEL_S3_URLSTYLE, MODEL_S3_KEY_ID, MODEL_S3_SECRET.
"""
import hashlib
import os
import sys
from pathlib import Path

DEST = Path("/app/models/nlu/muril_dialect_retrained/encoder/model.safetensors")
KEY = "muril_dialect_retrained/encoder/model.safetensors"


def fetch():
    import boto3
    from botocore.config import Config

    env = os.environ
    s3 = boto3.client(
        "s3", endpoint_url=env["MODEL_S3_ENDPOINT"], region_name=env.get("MODEL_S3_REGION") or "auto",
        aws_access_key_id=env["MODEL_S3_KEY_ID"], aws_secret_access_key=env["MODEL_S3_SECRET"],
        config=Config(s3={"addressing_style": env.get("MODEL_S3_URLSTYLE") or "path"}, retries={"max_attempts": 10}),
    )
    bucket = env["MODEL_S3_BUCKET"]
    want = s3.head_object(Bucket=bucket, Key=KEY)["Metadata"].get("sha256")
    tmp = DEST.with_suffix(".part")
    print(f"fetching MuRIL weights from bucket {bucket} ...", flush=True)
    s3.download_file(bucket, KEY, str(tmp))
    h = hashlib.sha256()
    with open(tmp, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
        if hasattr(os, "posix_fadvise"):  # the downloaded copy need not stay in page cache (counts as memory)
            os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
    if want and h.hexdigest() != want:
        sys.exit(f"model checksum mismatch: {h.hexdigest()} != {want}")
    tmp.rename(DEST)
    print(f"model ready ({DEST.stat().st_size} bytes, sha256 {h.hexdigest()[:12]}… ok)", flush=True)


if not DEST.exists():
    fetch()
port = os.environ.get("PORT", "8080")
os.execvp(sys.executable, [sys.executable, "scripts/serve.py", "--host", "0.0.0.0", "--port", port, "--no-open"])
