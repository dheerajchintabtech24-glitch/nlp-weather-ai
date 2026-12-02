"""Presentation UI for the weather NLP assistant.

  python scripts/serve.py                                   # retrained MuRIL (muril_dialect_retrained)
  python scripts/serve.py --nlu muril_dialect --port 7860   # original fine-tuned weights, if restored
  python scripts/serve.py --nlu rules --offline             # rule baseline / rollback

If the chosen model folder is missing or fails to load, the server falls back to the rule NLU.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import socket
import sys
import threading
import time
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import _bootstrap  # noqa: F401

from weather_nlp.assistant import WeatherAssistant
from weather_nlp.config import DIALECTS, MODELS_DIR, REPORTS_DIR, ROOT
from weather_nlp.dialogue.canonicalize import SLOT_KEYS
from weather_nlp.nlg.responder import condition_group
from weather_nlp.sessions import SessionError, SessionRequired, SessionStore

WEB_DIR = ROOT / "web"
ASR_LOCK = threading.Lock()
BOT: WeatherAssistant | None = None  # the loaded models; each conversation is BOT.new_conversation()
# Conversations, one per browser tab, issued by POST /api/session and named in the X-Session-Id header.
# Process memory only (development-grade): bounded, idle ones expire, a restart clears them.
STORE: SessionStore | None = None
SESSION_HEADER = "X-Session-Id"
ASR_MODEL = "openai/whisper-small"
META = {}


DEMO = [
    {
        "text": "बेंगलुरु में कल मौसम कैसा रहेगा?",
        "reply_lang": None,
        "title": "Standard Hindi · new query",
        "note": "Script ID reads Devanagari as Hindi. MuRIL jointly predicts weather_query with place=Bengaluru and date=tomorrow. The conversation state is created from scratch.",
    },
    {
        "text": "சென்னையில்?",
        "reply_lang": None,
        "title": "Tamil elliptical follow-up",
        "note": "Four tokens, no weather verb. Place becomes Chennai; date=tomorrow is carried across languages because the blackboard only stores canonical symbols.",
    },
    {
        "text": "நாளைக்கு கோவைல மழை வருமுங்களா?",
        "reply_lang": None,
        "title": "Kongu Tamil · rain in Coimbatore",
        "note": "Dialect ID should prefer Kongu (spoken locative கோவைல, particle -ங்க). Slots: place=Coimbatore, date=tomorrow, descriptor=rain.",
    },
    {
        "text": "और परसों?",
        "reply_lang": "ta",
        "title": "Hindi follow-up · reply in Tamil",
        "note": "Input language, dialect and reply language are independent. परसों updates the date; place carries over. The answer is rendered in Tamil from the same canonical state.",
    },
    {
        "text": "what about Madurai",
        "reply_lang": "hi",
        "title": "English follow-up · reply in Hindi",
        "note": "A short English place switch. Canonical place becomes Madurai; date still carries. Grounded NLG speaks Hindi.",
    },
    {
        "text": "काल्ह बलिया में बरखा होई का?",
        "reply_lang": None,
        "title": "Bhojpuri-influenced Hindi",
        "note": "काल्ह / बरखा / होई are Bhojpuri forms. The canonicaliser maps them onto the same date and rain symbols a standard Hindi sentence would produce.",
    },
    {
        "text": "अर रोहतक म्ह?",
        "reply_lang": None,
        "title": "Haryanvi elliptical follow-up",
        "note": "अर … म्ह is a Haryanvi follow-up frame. Place switches to Rohtak; rain and date are inherited from the Bhojpuri turn.",
    },
    {
        "text": "set an alarm for 6 am",
        "reply_lang": None,
        "title": "Out-of-scope intent",
        "note": "MuRIL was trained on all 60 MASSIVE intents, so it can reject non-weather requests instead of hallucinating a forecast.",
    },
]


def _jsonable(obj):
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if hasattr(obj, "item"):
        try:
            return obj.item()
        except Exception:
            pass
    if isinstance(obj, dict):
        return {str(k): _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    return str(obj)


def _slot_provenance(frame, state):
    out = {}
    slots = (state or {}).get("slots") or {}
    for key in SLOT_KEYS:
        now, fresh = slots.get(key), (frame or {}).get(key)
        if now is None:
            out[key] = "empty"
        elif fresh is not None:
            out[key] = "new"
        else:
            out[key] = "carried"
    return out


def _weather_view(tool):
    if not tool or tool.get("status") != "ok":
        return None
    p = tool.get("payload") or {}
    day = (p.get("days") or [None])[0]
    cur = p.get("current") or p.get("part") or {}
    code = cur.get("code") if cur else None
    if code is None and day:
        code = day.get("code")
    temp = cur.get("temp")
    if temp is None and day:
        temp = day.get("tmax")
    view = {
        "kind": p.get("kind"),
        "place": p.get("place"),
        "descriptor": p.get("descriptor"),
        "condition": condition_group(code) if code is not None else None,
        "code": code,
        "temp": temp,
        "tmax": day.get("tmax") if day else None,
        "tmin": day.get("tmin") if day else None,
        "pop": (cur.get("pop") if "pop" in cur else None) or (day.get("pop") if day else None),
        "humidity": cur.get("humidity"),
        "wind": cur.get("wind") or (day.get("wind") if day else None),
        "days": p.get("days") or [],
        "view": p.get("view"),
    }
    trip = p.get("trip")
    if p.get("kind") == "travel" and trip:
        origin = p.get("origin") or {}
        view["travel"] = {
            "km": trip.get("km"),
            "eta_min": trip.get("minutes"),
            "base_min": trip.get("base_minutes"),
            "factor": trip.get("factor"),
            "reason": trip.get("reason"),
            "source": trip.get("source"),
            "origin": (origin.get("names") or {}).get("en") or origin.get("canonical"),
        }
    return view


def pack(result: dict) -> dict:
    """JSON payload for the UI. Speech audio is fetched separately so /api/ask stays fast."""
    tool = result.get("tool") or {}
    speech_lang = result.get("speech_lang") or result.get("lang") or "en"
    speech_text = result.get("speech_text") or ""
    if not speech_text and result.get("response"):
        # Defensive: never leave the UI without a speakable string.
        from weather_nlp.speech_text import prepare_speech

        speech = prepare_speech(
            result["response"],
            speech_lang,
            result.get("dialect") or "standard",
            float(result.get("dialect_conf") or 0.0),
        )
        speech_lang = speech["speech_lang"]
        speech_text = speech["speech_text"]
        result = {**result, **speech}
    return _jsonable(
        {
            **result,
            "speech_lang": speech_lang,
            "speech_text": speech_text,
            "speech_base": result.get("speech_base") or speech_text,
            "speech_dialect": result.get("speech_dialect") or "standard",
            "provenance": _slot_provenance(result.get("frame"), result.get("state")),
            "weather": _weather_view(tool),
        }
    )


def _pct(x):
    return None if x is None else round(100 * float(x), 1)


def load_metrics():
    dialect = REPORTS_DIR / "dialect_id" / "summary.json"
    nlu = REPORTS_DIR / "nlu_eval_weather_main.json"
    ctx = REPORTS_DIR / "context_eval.json"
    out = {
        "dialect_id": {"svm": {"macro_f1": 0.923, "accuracy": 0.922}},
        "weather": {
            "rules": {"intent_acc": 86.7, "slot_f1": 67.8, "canon_f1": 87.3, "frame_acc": 64.3},
            "muril_std": {"intent_acc": 93.3, "slot_f1": 76.3, "canon_f1": 92.7, "frame_acc": 79.8},
            "muril_dialect": {"intent_acc": 97.2, "slot_f1": 81.8, "canon_f1": 95.8, "frame_acc": 88.7},
        },
        "context": {
            "rules": {"jga": 70.7, "intent_acc": 86.3},
            "muril_std": {"jga": 78.7, "intent_acc": 94.2},
            "muril_dialect": {"jga": 83.2, "intent_acc": 97.0},
        },
    }
    out["active"] = META.get("nlu")
    if dialect.exists():
        out["dialect_id"] = json.loads(dialect.read_text(encoding="utf-8"))
    # The original benchmark reports first, then the retrained model's (*_retrained); a name already read wins.
    weather = {}
    for path in (nlu, REPORTS_DIR / "nlu_eval_weather_retrained.json"):
        if not path.exists():
            continue
        rows = json.loads(path.read_text(encoding="utf-8")).get("results", {})
        for name, block in rows.items():
            all_row = (block or {}).get("ALL")
            if "+" in name or not all_row or name in weather:
                continue
            weather[name] = {
                "intent_acc": _pct(all_row.get("intent_acc")),
                "slot_f1": _pct(all_row.get("slot_f1")),
                "canon_f1": _pct(all_row.get("canon_f1")),
                "frame_acc": _pct(all_row.get("frame_acc")),
            }
    if weather:
        out["weather"] = weather
    context = {}
    for path in (ctx, REPORTS_DIR / "context_eval_retrained.json"):
        if not path.exists():
            continue
        rows = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(rows, dict):
            rows = rows.get("results") or rows.get("systems") or rows
        if not isinstance(rows, dict):
            continue
        for name, block in rows.items():
            if "/" in name or name in context:
                continue
            if isinstance(block, dict) and "ALL" in block:
                block = block["ALL"]
            if not isinstance(block, dict):
                continue
            context[name] = {
                "jga": _pct(block.get("jga")),
                "intent_acc": _pct(block.get("intent_acc")),
                "target_acc": _pct(block.get("target_acc")),
                "carry_acc": _pct(block.get("carry_acc")),
            }
    if context:
        out["context"] = context
    return out


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def log_message(self, fmt, *args):
        # The page polls /api/health every second while it waits; logging those would bury everything else.
        # Only the path is logged: session IDs travel in a header and never reach the log.
        path = urlparse(self.path).path
        if path.startswith("/api/") and path != "/api/health":
            print(f"{self.command} {path} {args[1] if len(args) > 1 else ''}")

    def _send(self, code, payload, mime="application/json; charset=utf-8", headers=None):
        raw = payload if isinstance(payload, (bytes, bytearray)) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def _session_error(self, e: SessionError):
        return self._send(e.status, {"error": e.message, "code": e.code})

    def _session(self, create_if_missing=False):
        """(id, session, created) for this request's X-Session-Id. With no ID, a fresh conversation of its own
        is created when allowed (old clients that never send one), else SessionRequired. Unknown IDs are never
        adopted (no fixation): they get SessionExpired."""
        sid = self.headers.get(SESSION_HEADER)
        if not sid:
            if not create_if_missing:
                raise SessionRequired(f"send the {SESSION_HEADER} header from POST /api/session")
            sid, session = STORE.create()
            return sid, session, True
        return sid, STORE.get(sid), False

    def _read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        return json.loads(self.rfile.read(n).decode("utf-8"))

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            body = (WEB_DIR / "index.html").read_bytes()
            return self._send(200, body, "text/html; charset=utf-8")
        if path == "/api/health":  # never touches or creates a session
            payload = {"ok": BOT is not None, **META}
            if not payload.get("nlu") and BOT is not None:
                payload["nlu"] = BOT.nlu.name
            if STORE is not None:
                payload["sessions"] = {"active": len(STORE), "capacity": STORE.capacity, "ttl_seconds": STORE.ttl, "storage": "memory"}
            return self._send(200, payload)
        if path == "/api/demo":
            return self._send(200, {"steps": DEMO})
        if path == "/api/metrics":
            return self._send(200, load_metrics())
        if path == "/api/state":
            if BOT is None:
                return self._send(503, {"error": "model still loading"})
            try:
                _, session, _ = self._session()
            except SessionError as e:
                return self._session_error(e)
            with session.lock:
                snap = session.bot.context.state.snapshot()
            return self._send(200, _jsonable(snap))
        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/transcribe":
            if not META.get("asr"):
                return self._send(503, {"error": "Whisper is still loading. Try again in a moment."})
            body = self._read_json()
            b64 = body.get("wav_b64") or ""
            try:
                wav = base64.b64decode(b64)
            except Exception:
                return self._send(400, {"error": "invalid audio"})
            if not wav or len(wav) > 4_000_000:
                return self._send(400, {"error": "audio missing or too long"})
            lang = body.get("lang") or None
            if lang in ("", "auto"):
                lang = None
            try:
                from weather_nlp.asr import transcribe_wav_bytes_meta

                with ASR_LOCK:
                    text, heard = transcribe_wav_bytes_meta(wav, lang=lang, model_name=ASR_MODEL)
            except Exception as e:
                print(f"transcribe error: {type(e).__name__}: {e}")
                return self._send(500, {"error": f"transcription failed: {e}"})
            if not text:
                return self._send(400, {"error": "heard nothing — try again closer to the mic"})
            return self._send(200, {"text": text, "model": ASR_MODEL, "lang": heard or lang or "auto"})
        if BOT is None:
            return self._send(503, {"error": "model still loading"})
        if path == "/api/session":  # a new, empty conversation for one browser tab
            self._read_json()  # read it even when unused: an unread body aborts the connection on Windows
            try:
                sid, _ = STORE.create()
            except SessionError as e:
                return self._session_error(e)
            return self._send(200, {"session": sid, "ttl_seconds": STORE.ttl})
        if path == "/api/reset":
            # Ends this tab's conversation and issues a new ID, so nothing of the old one (not even a late reply)
            # can reach the new one. An expired or missing ID simply gets a new conversation.
            self._read_json()
            old = self.headers.get(SESSION_HEADER)
            if old:
                try:
                    STORE.get(old)
                    STORE.drop(old)
                except SessionError as e:
                    if e.code != "session_expired":
                        return self._session_error(e)
            try:
                sid, _ = STORE.create()
            except SessionError as e:
                return self._session_error(e)
            return self._send(200, {"ok": True, "session": sid, "ttl_seconds": STORE.ttl})
        if path == "/api/cancel":
            body = self._read_json()
            text = (body.get("text") or "").strip()
            try:
                _, session, _ = self._session()
            except SessionError as e:
                return self._session_error(e)
            with session.lock:
                if text:
                    session.cancelled.add(text)
                undone = session.bot.context.undo_last(text or None)
                snap = session.bot.context.state.snapshot()
            return self._send(200, {"ok": True, "undone": undone, "state": _jsonable(snap)})
        if path == "/api/ask":
            body = self._read_json()
            text = (body.get("text") or "").strip()
            if not text:
                return self._send(400, {"error": "empty text"})
            reply_lang = body.get("reply_lang") or None
            if reply_lang == "auto":
                reply_lang = None
            here = body.get("here") if isinstance(body.get("here"), dict) else None
            try:
                sid, session, created = self._session(create_if_missing=True)
            except SessionError as e:
                return self._session_error(e)
            issued = {SESSION_HEADER: sid} if created else None  # a client that sent no ID learns its new one
            with session.lock:  # one request at a time per conversation; other conversations run in parallel
                if text in session.cancelled:
                    session.cancelled.discard(text)
                    return self._send(200, {"cancelled": True}, headers=issued)
                speech = body.get("speech") is True
                choice = body.get("place_choice") if speech and isinstance(body.get("place_choice"), str) else None
                result = session.bot.handle(text, reply_lang=reply_lang, here=here, speech=speech, place_choice=choice)
                if text in session.cancelled:
                    session.cancelled.discard(text)
                    session.bot.context.undo_last(text)
                    return self._send(200, {"cancelled": True}, headers=issued)
            if result.get("speech_place"):
                # Audit line: the transcript is untouched; only the place used for the lookup changed.
                print(f"speech place: {json.dumps(_jsonable(result['speech_place']), ensure_ascii=False)}  transcript={text!r}")
            return self._send(200, pack(result), headers=issued)
        if path == "/api/restyle":
            body = self._read_json()
            text = (body.get("text") or "").strip()
            lang = body.get("lang") or ""
            if not text or lang not in ("hi", "ta"):
                return self._send(400, {"error": "need a Hindi or Tamil reply to restyle"})
            return self._send(200, _jsonable(BOT.restyle(text, lang, body.get("dialect") or "standard")))
        if path == "/api/speak":
            body = self._read_json()
            text = (body.get("text") or "").strip()
            lang = body.get("lang") or "en"
            if not text:
                return self._send(400, {"error": "empty text"})
            try:
                from weather_nlp.tts import synthesize

                mp3 = synthesize(text, lang)
                return self._send(
                    200,
                    {
                        "lang": lang if lang in ("en", "hi", "ta") else "en",
                        "speech_audio": base64.b64encode(mp3.read_bytes()).decode("ascii"),
                        "speech_audio_mime": "audio/mpeg",
                    },
                )
            except Exception as e:
                return self._send(500, {"error": str(e)})
        self._send(404, {"error": "not found"})


def build_bot(nlu_name: str, offline: bool, normalize: bool) -> WeatherAssistant:
    requested, fallback = nlu_name, None
    nlu_dir = None if nlu_name == "rules" else MODELS_DIR / "nlu" / nlu_name
    if nlu_dir and not nlu_dir.exists():
        fallback = f"model folder {nlu_dir} not found"
        print(f"WARNING: {fallback}; falling back to rules")
        nlu_dir = None
        nlu_name = "rules"
    print(f"loading NLU={nlu_name}  offline={offline}  normalize={normalize}")
    try:
        bot = WeatherAssistant.from_dirs(nlu_dir, normalize=normalize, offline=offline)
    except Exception as e:
        fallback = f"failed to load {nlu_name}: {e}"
        print(f"WARNING: {fallback}; falling back to rules")
        nlu_dir, nlu_name = None, "rules"
        bot = WeatherAssistant.from_dirs(None, normalize=normalize, offline=offline)
    META.update(
        {
            # /api/health: "nlu" is what is serving; "nlu_fallback" says why it differs from "nlu_requested".
            "nlu": bot.nlu.name if nlu_name == "rules" else nlu_name,
            "nlu_requested": requested,
            "nlu_fallback": fallback,
            "dialect_id": bool(bot.dialect_id),
            "offline": offline,
            "normalize": normalize,
            "dialects": DIALECTS,
            "asr": False,
        }
    )
    return bot


def configure_sessions(ttl: float, capacity: int, sweep_every: float = 60.0) -> SessionStore:
    """The in-memory conversation store, plus a daemon thread that drops expired conversations."""
    global STORE
    STORE = SessionStore(lambda: BOT.new_conversation(), ttl=ttl, capacity=capacity)

    def sweeper(store=STORE):
        while True:
            time.sleep(min(sweep_every, ttl))
            store.sweep()

    threading.Thread(target=sweeper, daemon=True, name="session-sweeper").start()
    print(f"sessions: in memory (cleared on restart), idle TTL {ttl:.0f} s, at most {capacity}")
    return STORE


def load_asr(preferred: str):
    global ASR_MODEL
    from weather_nlp.asr import warmup

    for name in (preferred, "openai/whisper-tiny"):
        try:
            print(f"loading ASR={name}")
            warmup(name)
            ASR_MODEL = name
            META["asr"] = True
            META["asr_model"] = name
            print(f"whisper ready ({name})")
            return
        except Exception as e:
            print(f"ASR {name} failed: {e}")
    META["asr"] = False


class Server(ThreadingHTTPServer):
    """One server per port. On Windows, SO_REUSEADDR lets a second process bind a port that is already
    listening, so two servers would silently share it; bind exclusively there instead, so a second start
    fails with WinError 10048. Elsewhere keep SO_REUSEADDR for fast restarts."""

    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class _Tee:
    """Console output is unchanged; each line is also appended, timestamped, to the log file."""

    _lock = threading.Lock()

    def __init__(self, console, log):
        self.console, self.log, self._line_start = console, log, True

    def write(self, s):
        with self._lock:
            self.console.write(s)
            for part in s.splitlines(keepends=True):
                if self._line_start:
                    self.log.write(time.strftime("%Y-%m-%d %H:%M:%S  "))
                self.log.write(part)
                self._line_start = part.endswith("\n")
            self.log.flush()
        return len(s)

    def flush(self):
        self.console.flush()
        self.log.flush()

    def __getattr__(self, name):
        return getattr(self.console, name)


def main():
    global BOT
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nlu", default="muril_dialect_retrained", help="model folder under models/nlu, or 'rules'")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--normalize", action="store_true")
    ap.add_argument("--asr", default="openai/whisper-small", help="Whisper model id")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--open", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--log-file", type=Path, help="also append all console output, timestamped, to this file")
    ap.add_argument("--ui", choices=("v1", "v2"), default="v1", help="v1 = web/ (plain JS), v2 = web_v2/ (React build of frontend/)")
    ap.add_argument("--session-ttl", type=float, default=float(os.environ.get("WEATHER_SESSION_TTL", 1800)),
                    help="seconds a conversation may stay idle before it expires (env WEATHER_SESSION_TTL)")
    ap.add_argument("--max-sessions", type=int, default=int(os.environ.get("WEATHER_MAX_SESSIONS", 500)),
                    help="conversations kept in memory at once (env WEATHER_MAX_SESSIONS)")
    args = ap.parse_args()
    global WEB_DIR
    if args.ui == "v2":
        WEB_DIR = ROOT / "web_v2"
        if not (WEB_DIR / "index.html").exists():
            raise SystemExit("web_v2/ is missing: run `npm install` and `npm run build` in frontend/ first")
    configure_sessions(args.session_ttl, args.max_sessions)
    if args.log_file:
        args.log_file.parent.mkdir(parents=True, exist_ok=True)
        log = open(args.log_file, "a", encoding="utf-8")
        sys.stdout, sys.stderr = _Tee(sys.stdout, log), _Tee(sys.stderr, log)
    if not WEB_DIR.exists():
        raise SystemExit(f"missing frontend directory: {WEB_DIR}")
    url = f"http://{args.host}:{args.port}"

    # Bind before loading the model, so a busy port fails in seconds instead of after a 1 GB load.
    try:
        httpd = Server((args.host, args.port), Handler)
    except OSError as e:
        print(f"ERROR: cannot listen on {url}: {e}")
        print("Another server (or program) is already using this port. Stop it, or start with --port <other>.")
        raise SystemExit(2)

    def load():
        global BOT
        BOT = build_bot(args.nlu, args.offline, args.normalize)
        state = f"FALLBACK to rules: {META['nlu_fallback']}" if META.get("nlu_fallback") else "no fallback"
        print(
            f"READY  {url}  NLU={META['nlu']} (requested {META['nlu_requested']}, {state})  "
            f"dialect ID={'on' if META['dialect_id'] else 'off'}  weather={'mock' if args.offline else 'Open-Meteo'}"
        )
        load_asr(args.asr)

    print(f"NLP Weather AI  ->  {url}  (loading NLU '{args.nlu}'; /api/health says ok once ready)")
    threading.Thread(target=load, daemon=True).start()
    if args.open:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")


if __name__ == "__main__":
    main()
