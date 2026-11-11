"""Run a fixed set of TYPED queries through the assistant under ROOT and dump every answer to OUT (JSON).

Mock weather (offline) so answers are deterministic. Same inputs, same order, for the old and new code:
  - every MASSIVE en/hi/ta test sentence of the weather scenario (156 per language)
  - 150 non-weather MASSIVE test sentences per language (fixed sample)
  - weather sentences from the 7 dialect test sets (60 each)
  - 150 two-turn follow-ups (turn 1 then turn 2, often in another language)
  - hand-written: the site's sample chips, cross-language chains, and typed misspellings
Usage: typed_compare.py ROOT OUT
"""
import json
import random
import sys
from pathlib import Path

ROOT, OUT = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(ROOT))
from weather_nlp.assistant import WeatherAssistant

D = ROOT / "data/processed"
rng = random.Random(7)
singles = []
for lang in ("en", "hi", "ta"):
    rows = [json.loads(l) for l in (D / f"massive/{lang}_test.jsonl").open(encoding="utf-8")]
    singles += [r["text"] for r in rows if r["scenario"] == "weather"]
    singles += rng.sample([r["text"] for r in rows if r["scenario"] != "weather"], 150)
for f in sorted((D / "dialect").glob("*_test.jsonl")):
    singles += [json.loads(l)["text"] for l in f.open(encoding="utf-8") if '"scenario": "weather"' in l][:60]
singles += [
    "आज दिल्ली में मौसम कैसा है?", "काल्ह बलिया में बरखा होई का?", "रोहतक म्ह आज मींह होवैगी के?",
    "बेंगलुरु में बारिश होएगी क्या रे?", "நாளைக்கு கோவைல மழை வருமுங்களா?", "இன்னிக்கு சென்னைல மழை வருமா?",
    "மதுரைல இன்னைக்கு வானிலை எப்படிண்ணே?", "ஏலே நெல்லைல இன்னைக்கு மழை வருமா?", "what's the weather in Bengaluru tomorrow",
    # typed misspellings: must behave exactly as before (no sound matching for typed text)
    "आज भंगलुरू में मौसम कैसा है?", "कल मुमबाई में बारिश होगी क्या?", "நாளைக்கு மதுரியில் மழை வருமா?",
    "மதுரிக்கு நாளை மழை வருமா?", "weather in Bangaluru today", "will it rain in Chenai tomorrow",
]
chains = [
    ["बेंगलुरु में कल मौसम कैसा रहेगा?", "சென்னையில்?", "what about the day after?", "और दिल्ली में?"],
    ["what's the weather in Mumbai today", "कल?", "மதுரையில்?"],
    ["இன்று கோயம்புத்தூரில் மழை வருமா?", "and in Pune?", "वहाँ कल?"],
    ["आज भंगलुरू में मौसम कैसा है?", "சென்னையில்?"],
]
for line in (D / "followup/followup_150_13.jsonl").open(encoding="utf-8"):
    r = json.loads(line)
    chains.append([r["turn1"]["text"], r["turn2"]["text"]])

bot = WeatherAssistant.from_dirs(ROOT / "models/nlu/muril_dialect_retrained", offline=True)
KEEP = ("lang", "dialect", "nlu", "frame", "mode", "state", "tool", "reply_lang", "response", "response_standard",
        "reply_dialect", "reply_rewrites", "speech_text")


def run(text):
    out = bot.handle(text)
    assert out.get("speech_place") is None, text  # typed text never gets a speech correction
    return json.loads(json.dumps({k: out.get(k) for k in KEEP}, ensure_ascii=False, default=str))


results = {"singles": [], "chains": []}
for t in singles:
    bot.reset()
    results["singles"].append([t, run(t)])
for chain in chains:
    bot.reset()
    results["chains"].append([[t, run(t)] for t in chain])
OUT.write_text(json.dumps(results, ensure_ascii=False, indent=0), encoding="utf-8")
print(f"{len(singles)} single queries, {len(chains)} chains ({sum(map(len, chains))} turns) -> {OUT}")
