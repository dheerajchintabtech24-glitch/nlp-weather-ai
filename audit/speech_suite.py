"""Spoken-question suite against a running server: edge-tts audio -> /api/transcribe (Whisper) -> /api/ask
with speech:true, exactly what the page sends. Also typed and clarification steps. Usage: speech_suite.py PORT"""
import base64
import io
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the repository root
sys.stdout.reconfigure(encoding="utf-8")
import librosa
import numpy as np
import soundfile as sf

from weather_nlp.tts import synthesize

PORT = int(sys.argv[1])
FAIL = []


def post(path, body=None):
    data = json.dumps(body).encode() if body is not None else b""
    with urlopen(Request(f"http://127.0.0.1:{PORT}{path}", data, {"Content-Type": "application/json"}), timeout=180) as r:
        return json.loads(r.read())


def hear(lang, text):
    audio, _ = librosa.load(synthesize(text, lang), sr=16000, mono=True)
    buf = io.BytesIO()
    sf.write(buf, (np.clip(audio, -1, 1) * 32767).astype("<i2"), 16000, format="WAV", subtype="PCM_16")
    return post("/api/transcribe", {"wav_b64": base64.b64encode(buf.getvalue()).decode(), "lang": "auto"})


def show(label, a, want_place=None, want_date=None, want=None):
    place = ((a.get("state") or {}).get("slots") or {}).get("place") or {}
    date = ((a.get("state") or {}).get("slots") or {}).get("date")
    got = place.get("canonical")
    ok = True
    if want_place is not None:
        ok &= got == want_place
    if want_date is not None:
        ok &= date == want_date
    if want:
        ok &= want(a)
    if not ok:
        FAIL.append(label)
    print(f"{'PASS' if ok else 'FAIL'} {label}\n     text: {a['text']}\n     speech_place: {json.dumps(a.get('speech_place'), ensure_ascii=False)}"
          f"\n     state: place={got} date={date} intent={a['nlu']['intent']} mode={a['mode']}\n     reply: {a['response']}", flush=True)


def spoken(label, lang, said, want_place=None, want_date=None, want=None, reset=True):
    if reset:
        post("/api/reset")
    tr = hear(lang, said)
    a = post("/api/ask", {"text": tr["text"], "reply_lang": "auto", "speech": True})
    print(f"---- {label}: said '{said}' -> Whisper '{tr['text']}' ({tr['lang']})")
    show(label, a, want_place, want_date, want)
    return a


def typed(label, text, want_place=None, want_date=None, want=None, reset=False, **extra):
    if reset:
        post("/api/reset")
    a = post("/api/ask", {"text": text, "reply_lang": "auto", **extra})
    print(f"---- {label}: {'speech transcript' if extra.get('speech') else 'typed'} '{text}' {extra.get('place_choice') or ''}")
    show(label, a, want_place, want_date, want)
    return a


no_correction = lambda a: a.get("speech_place") is None
print("==== required cities (spoken)")
spoken("hi Bengaluru", "hi", "आज बेंगलुरु में मौसम कैसा है?", "Bengaluru")
spoken("hi Delhi", "hi", "आज दिल्ली में मौसम कैसा है?", "Delhi")
spoken("hi Mumbai", "hi", "कल मुंबई में बारिश होगी क्या?", "Mumbai")
spoken("ta Bengaluru", "ta", "இன்று பெங்களூருவில் வானிலை எப்படி இருக்கிறது?", "Bengaluru")
spoken("ta Chennai", "ta", "இன்று சென்னையில் வானிலை எப்படி இருக்கிறது?", "Chennai")
spoken("ta Madurai", "ta", "நாளைக்கு மதுரையில் மழை வருமா?", "Madurai")
print("\n==== English speech (must be unchanged: exact lookup, no correction)")
spoken("en Bengaluru", "en", "What is the weather in Bengaluru today?", "Bengaluru", want=no_correction)
spoken("en Chennai", "en", "Will it rain in Chennai tomorrow?", "Chennai", {"offset": 1}, want=no_correction)
print("\n==== correctly transcribed names stay unchanged (transcripts as Whisper writes them)")
typed("exact hi", "आज दिल्ली में मौसम कैसा है", "Delhi", want=no_correction, reset=True, speech=True)
typed("exact ta", "இன்று சென்னையில் வானிலை எப்படி இருக்கிறது?", "Chennai", want=no_correction, reset=True, speech=True)
print("\n==== unknown cities must not become known ones")
known = {"Bengaluru", "Mangaluru", "Madurai", "Mathura", "Gorakhpur", "Gurugram", "Chennai", "Indore"}
spoken("unknown hi (spoken)", "hi", "गोंडोर में मौसम कैसा है?", want=lambda a: (a.get("speech_place") is None))
spoken("unknown ta (spoken, real town outside the gazetteer)", "ta", "சிதம்பரத்தில் இன்று வானிலை எப்படி?",
       want=lambda a: a.get("speech_place") is None)
typed("unknown hi transcript", "झुमरीतलैया में आज मौसम कैसा है?", want=no_correction, reset=True, speech=True)
typed("unknown en transcript", "weather in Qwertyuiopville today", want=no_correction, reset=True, speech=True)
print("\n==== ambiguous: ask, then the choice answers the same question")
is_clarify = lambda a: (a.get("speech_place") or {}).get("status") == "clarify" and (a.get("tool") or {}).get("error") == "clarify_place"
spoken("ambiguous ta (spoken)", "ta", "மதுரிக்கு நாளை மழை வருமா?")
q = "மதுறிக்கு நாளை மரை வருமா?"  # what Whisper wrote for the spoken line above; MuRIL tags மதுறிக்கு as the place
typed("ambiguous ta transcript", q, want=is_clarify, reset=True, speech=True)
typed("  -> button Madurai", q, "Madurai", {"offset": 1}, speech=True, place_choice="Madurai")
typed("ambiguous ta transcript again", q, want=is_clarify, reset=True, speech=True)
typed("  -> typed answer மதுரையில்?", "மதுரையில்?", "Madurai", {"offset": 1})
typed("ambiguous en transcript", "will it rain in Madurra tomorrow", reset=True, speech=True)
print("\n==== typed misspellings stay as before (no sound matching for typed text)")
typed("typed hi", "आज भंगलुरू में मौसम कैसा है?", want=lambda a: no_correction(a) and a["tool"].get("error") == "place_not_found", reset=True)
typed("typed ta", q, want=lambda a: no_correction(a) and a["tool"].get("error") == "place_not_found", reset=True)
print("\n==== cross-language follow-ups keep the state")
spoken("1 spoken hi", "hi", "कल बेंगलुरु में मौसम कैसा रहेगा?", "Bengaluru", {"offset": 1})
spoken("2 spoken ta follow-up", "ta", "சென்னையில்?", "Chennai", {"offset": 1}, reset=False)
typed("3 typed en follow-up", "what about today", "Chennai", {"offset": 0})
spoken("4 spoken hi follow-up", "hi", "और मुंबई में?", "Mumbai", {"offset": 0}, reset=False)
print(f"\n{'ALL PASS' if not FAIL else 'FAILED: ' + ', '.join(FAIL)}")
