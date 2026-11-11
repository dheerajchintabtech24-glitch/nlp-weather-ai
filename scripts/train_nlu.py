"""Fine-tune the joint intent + slot model (optionally with a dialect head) on MASSIVE (+ dialect data).

Examples
  # full run (GPU / Colab recommended): MuRIL on en+hi+ta with dialect augmentation
  python scripts/train_nlu.py --encoder google/muril-base-cased --name muril_dialect

  # no-augmentation baseline for the ablation
  python scripts/train_nlu.py --encoder google/muril-base-cased --name muril_std --no-dialects

  # quick CPU run on a subset
  python scripts/train_nlu.py --name quick --max-per-file 1500 --epochs 1
"""

import argparse
import sys
from pathlib import Path

import _bootstrap  # noqa: F401
import torch
import transformers

from weather_nlp.config import DIALECT_DIR, LANGUAGES, MODELS_DIR, ROOT
from weather_nlp.nlu.data import load_rows
from weather_nlp.nlu.train import train


def hub_revision(encoder: str):
    """Commit of a Hub encoder as resolved from the local cache (None for a local folder)."""
    try:
        from huggingface_hub import try_to_load_from_cache

        path = try_to_load_from_cache(encoder, "config.json")
        return Path(path).parent.name if isinstance(path, str) else None
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--encoder", default="google/muril-base-cased", help="e.g. google/muril-base-cased, xlm-roberta-base")
    ap.add_argument("--name", required=True)
    ap.add_argument("--langs", nargs="+", default=LANGUAGES)
    ap.add_argument("--no-dialects", action="store_true", help="train on standard MASSIVE only (ablation baseline)")
    ap.add_argument("--dialect-head", action="store_true", help="multi-task: also predict the dialect")
    ap.add_argument("--scenarios", nargs="*", help="restrict to MASSIVE scenarios, e.g. weather datetime")
    ap.add_argument("--max-per-file", type=int, help="subsample each source file (for quick CPU runs)")
    ap.add_argument("--max-dev-per-file", type=int, default=400)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=3e-5)
    ap.add_argument("--max-length", type=int, default=64)
    ap.add_argument("--freeze-embeddings", action="store_true", help="freeze word embeddings (much faster on CPU)")
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--threads", type=int)
    ap.add_argument("--dialect-dir", type=Path, help="read synthetic dialect files from here instead of data/processed/dialect")
    ap.add_argument("--checkpoint-dir", type=Path, help="also save the model after every epoch under this folder (epoch_N)")
    args = ap.parse_args()

    use_dialects = not args.no_dialects
    train_rows = load_rows(args.langs, "train", use_dialects, args.scenarios, args.max_per_file, args.seed, dialect_dir=args.dialect_dir)
    dev_rows = load_rows(args.langs, "dev", use_dialects, args.scenarios, args.max_dev_per_file, args.seed, dialect_dir=args.dialect_dir)
    dialect_dir = Path(args.dialect_dir or DIALECT_DIR).resolve()
    data_note = {
        "command": "python scripts/train_nlu.py " + " ".join(sys.argv[1:]),
        "dialect_dir": str(dialect_dir.relative_to(ROOT)) if dialect_dir.is_relative_to(ROOT) else str(dialect_dir),
        "encoder_revision": hub_revision(args.encoder),
        "versions": {"torch": torch.__version__, "transformers": transformers.__version__},
    }
    train(
        train_rows,
        dev_rows,
        encoder=args.encoder,
        out_dir=MODELS_DIR / "nlu" / args.name,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        max_length=args.max_length,
        dialect_head=args.dialect_head,
        freeze_embeddings=args.freeze_embeddings,
        seed=args.seed,
        threads=args.threads,
        meta_extra=data_note,
        checkpoint_dir=args.checkpoint_dir,
    )


if __name__ == "__main__":
    main()
