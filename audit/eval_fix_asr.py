"""Check Gazetteer.sounds_like (code under ROOT).

1. Known Whisper spellings / transliterations -> expected place list ([] = leave alone, 2+ = ask).
2. Precision on real text: every place_name span in MASSIVE en/hi/ta dev+test and the dialect test sets
   that the exact gazetteer lookup misses. These are correctly typed names of places outside the gazetteer
   (or spelled differently), so a single city returned for them is a redirect to check by hand.
3. For reference: the same matcher on every non-place word (what an un-gated whole-text fix would do).
Usage: eval_fix_asr.py ROOT
"""
import collections
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")
from weather_nlp.knowledge import gazetteer
from weather_nlp.nlu.metrics import bio_spans

gaz = gazetteer()
CASES = [
    # Whisper-small spellings seen in the mic tests
    ("भेंगलुरू", ["Bengaluru"]), ("भंगलुरू", ["Bengaluru"]), ("मुमबाई", ["Mumbai"]), ("जैपूर", ["Jaipur"]),
    ("இந்து பெங்கலோருவில்", ["Bengaluru"]), ("மதுரியில்", ["Madurai"]), ("ஹைதராபாத்தில்", ["Hyderabad"]),
    # Latin: English names and romanised Hindi/Tamil
    ("Bangaluru", ["Bengaluru"]), ("Chenai", ["Chennai"]), ("Mumbay", ["Mumbai"]), ("Dilhi", ["Delhi"]),
    ("Madhurai", ["Madurai"]), ("Kolkatta", ["Kolkata"]),
    # equally close to two places: must ask
    ("मदुरा", ["Madurai"]), ("மதுரி", ["Madurai", "Mathura"]), ("Madura", ["Madurai"]), ("மதுரிக்கு", ["Madurai", "Mathura"]),
    # unknown or unrelated: must stay unmapped
    ("இந்து", []), ("गोंडोर", []), ("Gondor", []), ("Qwertyuiopville", []), ("Paris", []), ("London", []),
    ("रामपुर", []), ("சிதம்பரத்தில்", []), ("தஞ்சாவூரில்", []), ("झुमरीतलैया", []), ("Accra", []),
]
print("== cases")
bad = 0
for value, want in CASES:
    got = [gaz.lookup(value)] if gaz.lookup(value) else gaz.sounds_like(value)
    bad += got != want
    print(f"{'OK ' if got == want else 'BAD'} {value} -> {got} (want {want})")
print(f"{len(CASES) - bad}/{len(CASES)} cases as expected")

files = [ROOT / "data/processed/massive" / f"{l}_{p}.jsonl" for l in ("en", "hi", "ta") for p in ("dev", "test")]
files += sorted((ROOT / "data/processed/dialect").glob("*_test.jsonl"))
spans = missed = 0
single, multi = collections.Counter(), collections.Counter()
words = word_hits = 0
for f in files:
    for line in f.open(encoding="utf-8"):
        r = json.loads(line)
        toks, tags = r["tokens"], r["tags"]
        place_idx = set()
        for typ, a, b in bio_spans(tags):
            if typ != "place_name":
                continue
            place_idx.update(range(a, b))
            spans += 1
            value = " ".join(toks[a:b])
            if gaz.lookup(value):
                continue
            missed += 1
            got = gaz.sounds_like(value)
            if len(got) == 1:
                single[(value, got[0])] += 1
            elif got:
                multi[(value, "/".join(got))] += 1
        for i, t in enumerate(toks):
            if i not in place_idx and not gaz.lookup(t):
                words += 1
                word_hits += bool(gaz.sounds_like(t))
print(f"\n== {spans} place_name spans in typed en/hi/ta text; {missed} not in the gazetteer")
print(f"mapped to one gazetteer city: {sum(single.values())}; would ask (2+ cities): {sum(multi.values())}")
for (v, c), n in single.most_common(80):
    print(f"  one  {n:3d}  {v} -> {c}")
for (v, c), n in multi.most_common(40):
    print(f"  ask  {n:3d}  {v} -> {c}")
print(f"\n(reference) non-place words that would match without the NLU place gate: {word_hits} of {words}")
