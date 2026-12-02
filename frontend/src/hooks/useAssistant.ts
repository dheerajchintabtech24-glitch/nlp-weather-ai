import { useCallback, useEffect, useRef, useState } from "react";
import { api, type AskResult, type Health } from "@/lib/api";
import { blobToB64, startRecording, type Recording } from "@/lib/audio";
import { sleep } from "@/lib/utils";

export type Msg =
  | { id: number; role: "user"; text: string; via: "text" | "speech" | "choice"; heard?: string; replyLang?: string }
  | { id: number; role: "bot"; data: AskResult; text: string; dialect: string; rewrites: { from: string; to: string }[] }
  | { id: number; role: "note"; text: string };

type NewMsg = Msg extends infer M ? (M extends { id: number } ? Omit<M, "id"> : never) : never;

export type Stage ={ t: string; d: string };
export type Process = { title: string; steps: Stage[]; active: number; startedAt: number; done?: boolean };

export const ASR_STEPS: Stage[] = [
  { t: "Speech front-end", d: "Microphone waveform, downsampled to 16 kHz mono." },
  { t: "Spoken-language head", d: "Whisper picks English, Hindi or Tamil inside one decode." },
  { t: "Greedy transcription", d: "One greedy pass, so a short question does not wait on beam search." },
];

export const NLP_STEPS: Stage[] = [
  { t: "Language identification", d: "Devanagari, Tamil or Latin script; romanised cues can override English." },
  { t: "Dialect classification", d: "Character n-gram SVM, gated by script." },
  { t: "Intent and slot tagging", d: "MuRIL intent plus BIO slots: place, date, time of day, descriptor." },
  { t: "Canonicalisation", d: "Places and dates become language-independent symbols." },
  { t: "Dialogue state", d: "Place and date carry into the next turn, in any language." },
  { t: "Weather grounding", d: "Open-Meteo forecast; every number in the reply comes from it." },
  { t: "Reply generation", d: "Grounded template, dialect transfer, neural voice." },
];

const NOTHING_HEARD = "I didn't catch that. Tap the mic, ask your weather question, then tap again.";

let nextId = 1;

export function useAssistant() {
  const [health, setHealth] = useState<Health | null>(null);
  const [online, setOnline] = useState<"connecting" | "loading" | "ready" | "offline">("connecting");
  const [messages, setMessages] = useState<Msg[]>([]);
  const [latest, setLatest] = useState<AskResult | null>(null);
  const [process, setProcess] = useState<Process | null>(null);
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [replyLang, setReplyLang] = useState("auto");
  const [micLang, setMicLang] = useState("auto");
  const [tts, setTts] = useState(true);

  const here = useRef<{ lat: number; lon: number } | null>(null);
  const abort = useRef<AbortController | null>(null);
  const gen = useRef(0);
  const timer = useRef<number | null>(null);
  const audio = useRef<HTMLAudioElement | null>(null);
  const rec = useRef<Recording | null>(null);
  const inflight = useRef("");
  const ttsRef = useRef(tts);
  ttsRef.current = tts;

  const push = useCallback((m: NewMsg) => {
    const msg = { ...m, id: nextId++ } as Msg;
    setMessages((xs) => [...xs, msg]);
    return msg.id;
  }, []);

  const stopStages = () => {
    if (timer.current) window.clearInterval(timer.current);
    timer.current = null;
  };

  const runStages = useCallback((steps: Stage[], title: string) => {
    stopStages();
    const startedAt = Date.now();
    setProcess({ title, steps, active: 0, startedAt });
    timer.current = window.setInterval(() => {
      setProcess((p) => (p && !p.done ? { ...p, active: Math.min(p.active + 1, p.steps.length - 1) } : p));
    }, 650);
  }, []);

  const stopSpeaking = useCallback(() => {
    audio.current?.pause();
    audio.current = null;
    window.speechSynthesis?.cancel();
    setSpeaking(false);
  }, []);

  // Resolves when the spoken reply has finished (or could not play), so the demo tour can wait for it.
  const speechDone = useRef<Promise<void>>(Promise.resolve());

  const speak = useCallback(
    (text: string, lang: string) =>
      new Promise<void>((finish) => {
        if (!ttsRef.current || !text) return finish();
        stopSpeaking();
        const myGen = gen.current;
        api
          .speak(text, lang)
          .then(async (out) => {
            if (myGen !== gen.current) return finish();
            const a = new Audio(`data:${out.speech_audio_mime || "audio/mpeg"};base64,${out.speech_audio}`);
            audio.current = a;
            a.onplaying = () => setSpeaking(true);
            a.onended = a.onpause = a.onerror = () => {
              if (audio.current === a) audio.current = null;
              setSpeaking(false);
              finish();
            };
            await a.play();
          })
          .catch(() => {
            if (myGen !== gen.current || !window.speechSynthesis) return finish();
            const u = new SpeechSynthesisUtterance(text);
            u.lang = { en: "en-IN", hi: "hi-IN", ta: "ta-IN" }[lang] || "en-IN";
            u.rate = 0.95;
            u.onstart = () => setSpeaking(true);
            u.onend = u.onerror = () => {
              setSpeaking(false);
              finish();
            };
            window.speechSynthesis.speak(u);
          });
      }),
    [stopSpeaking],
  );

  const ask = useCallback(
    async (
      text: string,
      opts: { via?: "text" | "speech"; heard?: string; choice?: { canonical: string; label: string }; replyLang?: string | null } = {},
    ) => {
      text = text.trim();
      if (!text || busy) return;
      const myGen = ++gen.current;
      const reply = opts.replyLang || replyLang;
      setBusy(true);
      inflight.current = text;
      abort.current = new AbortController();
      push({ role: "user", text: opts.choice ? opts.choice.label : text, via: opts.choice ? "choice" : opts.via || "text", heard: opts.heard, replyLang: reply });
      runStages(NLP_STEPS, "Understanding");
      try {
        const data = await api.ask(
          {
            text,
            reply_lang: reply,
            here: here.current,
            speech: opts.via === "speech",
            place_choice: opts.choice?.canonical,
          },
          abort.current.signal,
        );
        if (myGen !== gen.current) return;
        stopStages();
        if (data.cancelled) {
          setProcess(null);
          return;
        }
        setProcess((p) =>
          p ? { ...p, title: "What the pipeline decided", steps: data.trace.map((r) => ({ t: r.title, d: r.detail })), active: data.trace.length, done: true } : p,
        );
        setLatest(data);
        await sleep(450);
        if (myGen !== gen.current) return;
        push({ role: "bot", data, text: data.response, dialect: data.reply_dialect || "standard", rewrites: data.reply_rewrites || [] });
        setProcess(null);
        speechDone.current = speak(data.speech_text || data.response, data.speech_lang || data.lang);
        return data;
      } catch (err) {
        if (myGen !== gen.current || (err as Error).name === "AbortError") return;
        stopStages();
        setProcess(null);
        push({ role: "note", text: `Could not reach the assistant. ${(err as Error).message}` });
      } finally {
        if (myGen === gen.current) {
          setBusy(false);
          inflight.current = "";
        }
      }
    },
    [busy, push, replyLang, runStages, speak],
  );

  const stop = useCallback(() => {
    const text = inflight.current;
    gen.current += 1;
    abort.current?.abort();
    stopStages();
    setProcess(null);
    stopSpeaking();
    setBusy(false);
    inflight.current = "";
    if (text) api.cancel(text).catch(() => {});
  }, [stopSpeaking]);

  const restyle = useCallback(
    async (msgId: number, dialect: string) => {
      const msg = messages.find((m) => m.id === msgId);
      if (!msg || msg.role !== "bot") return;
      const out = await api.restyle(msg.data.response_standard, msg.data.reply_lang, dialect);
      setMessages((xs) => xs.map((m) => (m.id === msgId && m.role === "bot" ? { ...m, text: out.response, dialect: out.reply_dialect, rewrites: out.reply_rewrites } : m)));
      if (msg.data.reply_lang === msg.data.speech_lang) speechDone.current = speak(out.speech_text, out.speech_lang);
    },
    [messages, speak],
  );

  const reset = useCallback(async () => {
    stop();
    await api.reset().catch(() => {});
    setMessages([]);
    setLatest(null);
  }, [stop]);

  // Microphone: Whisper on the server when it is loaded, the browser recogniser otherwise.
  const browserRec = useRef<any>(null);
  const browserText = useRef("");
  const [interim, setInterim] = useState("");

  const startMic = useCallback(async () => {
    if (busy || listening) return;
    stopSpeaking();
    const Ctor = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    try {
      if (!health?.asr && Ctor) {
        const r = new Ctor();
        r.lang = { auto: "en-IN", en: "en-IN", hi: "hi-IN", ta: "ta-IN" }[micLang] || "en-IN";
        r.interimResults = true;
        r.continuous = true;
        browserText.current = "";
        r.onresult = (e: any) => {
          let fin = browserText.current;
          let tmp = "";
          for (let i = e.resultIndex; i < e.results.length; i++) {
            if (e.results[i].isFinal) fin = `${fin} ${e.results[i][0].transcript}`.trim();
            else tmp += e.results[i][0].transcript;
          }
          browserText.current = fin;
          setInterim(`${fin} ${tmp}`.trim());
        };
        browserRec.current = r;
        r.start();
        setListening(true);
        return;
      }
      if (!health?.asr) throw new Error("the speech model is still loading");
      rec.current = await startRecording();
      setListening(true);
    } catch (err) {
      setListening(false);
      const name = (err as Error).name;
      push({
        role: "note",
        text:
          name === "NotAllowedError"
            ? "The microphone is blocked for this page. Allow it from the address bar."
            : `Could not start the microphone: ${(err as Error).message}`,
      });
    }
  }, [busy, health?.asr, listening, micLang, push, stopSpeaking]);

  const stopMic = useCallback(async () => {
    setListening(false);
    if (browserRec.current) {
      const r = browserRec.current;
      browserRec.current = null;
      await new Promise<void>((done) => {
        r.onend = () => done();
        setTimeout(done, 2500);
        try {
          r.stop();
        } catch {
          done();
        }
      });
      const text = (browserText.current || interim).trim();
      setInterim("");
      if (text.length < 2) return void push({ role: "note", text: NOTHING_HEARD });
      return void ask(text, { via: "speech" });
    }
    const r = rec.current;
    rec.current = null;
    if (!r) return;
    const out = await r.stop();
    if (!out) return void push({ role: "note", text: NOTHING_HEARD });
    const myGen = ++gen.current;
    setBusy(true);
    abort.current = new AbortController();
    runStages(ASR_STEPS, "Transcribing");
    try {
      const t = await api.transcribe(await blobToB64(out.wav), micLang, abort.current.signal);
      if (myGen !== gen.current) return;
      stopStages();
      setProcess(null);
      setBusy(false);
      await ask(t.text, { via: "speech", heard: t.lang });
    } catch (err) {
      if (myGen !== gen.current || (err as Error).name === "AbortError") return;
      stopStages();
      setProcess(null);
      setBusy(false);
      push({ role: "note", text: `Could not transcribe: ${(err as Error).message}` });
    }
  }, [ask, interim, micLang, push, runStages]);

  const micLevel = useCallback(() => rec.current?.level() ?? 0.25 + Math.random() * 0.3, []);

  // Boot: wait for the model, then keep polling until Whisper is ready.
  useEffect(() => {
    let alive = true;
    (async () => {
      for (let i = 0; i < 600 && alive; i++) {
        try {
          const h = await api.health();
          if (!alive) return;
          setHealth(h);
          setOnline(h.ok ? "ready" : "loading");
          if (h.ok && h.asr) return;
        } catch {
          setOnline(i > 8 ? "offline" : "connecting");
        }
        await sleep(i < 20 ? 500 : 2000);
      }
    })();
    navigator.geolocation?.getCurrentPosition(
      (pos) => (here.current = { lat: pos.coords.latitude, lon: pos.coords.longitude }),
      () => {},
      { enableHighAccuracy: false, timeout: 8000, maximumAge: 300000 },
    );
    return () => {
      alive = false;
    };
  }, []);

  return {
    health,
    online,
    messages,
    latest,
    process,
    busy,
    listening,
    speaking,
    interim,
    replyLang,
    setReplyLang,
    micLang,
    setMicLang,
    tts,
    setTts,
    ask,
    stop,
    restyle,
    reset,
    startMic,
    stopMic,
    micLevel,
    stopSpeaking,
    waitForSpeech: () => speechDone.current,
  };
}

export type Assistant = ReturnType<typeof useAssistant>;
