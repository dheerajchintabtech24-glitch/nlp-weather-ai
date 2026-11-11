"""Re-measure the MuRIL claim stated in the report and the website: final LayerNorm gain ~0.015, last-layer vectors tiny
(mean |h| ~0.005) and nearly identical across tokens (mean pairwise cosine 0.98 at layer 12 vs 0.48 at layer 6).
Uses the verified local copy of google/muril-base-cased (revision afd9f36), offline."""
import os
import sys

os.environ["HF_HUB_OFFLINE"] = "1"
import torch
from transformers import AutoModel, AutoTokenizer

sys.stdout.reconfigure(encoding="utf-8")
name, rev = "google/muril-base-cased", "afd9f36c7923d54e97903922ff1b260d091d202f"
tok = AutoTokenizer.from_pretrained(name, revision=rev)
model = AutoModel.from_pretrained(name, revision=rev, output_hidden_states=True).eval()
ln = model.encoder.layer[-1].output.LayerNorm
print(f"final LayerNorm gain: mean {ln.weight.mean():.4f}  mean|.| {ln.weight.abs().mean():.4f}  bias mean|.| {ln.bias.abs().mean():.4f}")

sents = ["what is the weather in Bengaluru today", "will it rain in Chennai tomorrow", "आज दिल्ली में मौसम कैसा है",
         "कल मुंबई में बारिश होगी क्या", "நாளைக்கு மதுரையில் மழை வருமா", "இன்று சென்னையில் வானிலை எப்படி இருக்கிறது",
         "set an alarm for six in the morning", "play some music by A R Rahman"]
enc = tok(sents, return_tensors="pt", padding=True)
with torch.no_grad():
    hs = model(**enc).hidden_states  # 13 tensors: embeddings + 12 layers
mask = enc["attention_mask"].bool()


def stats(h):
    v = h[mask]                          # all real tokens
    n = torch.nn.functional.normalize(v, dim=-1)
    cos = n @ n.T
    off = cos[~torch.eye(len(v), dtype=torch.bool)]
    return v.abs().mean().item(), off.mean().item()


for layer in (6, 12):
    a, c = stats(hs[layer])
    print(f"layer {layer:2d}: mean |h| {a:.4f}   mean pairwise cosine across tokens {c:.3f}")
print(f"tokens compared: {int(mask.sum())}")
