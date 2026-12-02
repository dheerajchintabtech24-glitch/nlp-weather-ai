import { AnimatePresence, motion } from "framer-motion";
import { ArrowUp, Check, Loader2, Mic, RotateCcw, Sparkles, Square, Volume2, VolumeX } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import type { Assistant, Msg } from "@/hooks/useAssistant";
import { DIALECT, LANG, LANG_TINT, cn } from "@/lib/utils";

const CHIPS = [
  { q: "आज दिल्ली में मौसम कैसा है?", tag: "Hindi" },
  { q: "काल्ह बलिया में बरखा होई का?", tag: "Bhojpuri" },
  { q: "रोहतक म्ह आज मींह होवैगी के?", tag: "Haryanvi" },
  { q: "बेंगलुरु में बारिश होएगी क्या रे?", tag: "Bambaiya" },
  { q: "நாளைக்கு கோவைல மழை வருமுங்களா?", tag: "Kongu" },
  { q: "இன்னிக்கு சென்னைல மழை வருமா?", tag: "Chennai" },
  { q: "மதுரைல இன்னைக்கு வானிலை எப்படிண்ணே?", tag: "Madurai" },
  { q: "ஏலே நெல்லைல இன்னைக்கு மழை வருமா?", tag: "Nellai" },
  { q: "what's the weather in Bengaluru tomorrow", tag: "English" },
  { q: "and the day after?", tag: "Follow-up" },
  { q: "how long will it take to get there?", tag: "Travel" },
];

export function Chat({ a }: { a: Assistant }) {
  const [text, setText] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = box.current;
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }, [a.messages.length, a.process?.active, a.process?.done]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!text.trim()) return;
    a.ask(text);
    setText("");
  };

  const lastBot = [...a.messages].reverse().find((m) => m.role === "bot")?.id;

  return (
    <div className="glass relative flex h-[min(760px,calc(100svh-7rem))] min-h-[560px] flex-col overflow-hidden rounded-3xl">
      <div className="flex items-center justify-between gap-3 border-b border-line px-4 py-3 sm:px-5">
        <div className="flex items-center gap-2.5">
          <span className="relative grid size-8 place-items-center rounded-full bg-gradient-to-br from-sky/40 to-dusk/40">
            <Sparkles className="size-4" aria-hidden="true" />
            {a.speaking && <span className="absolute inset-0 animate-ping rounded-full ring-2 ring-sky/50" />}
          </span>
          <div>
            <p className="text-sm font-semibold leading-tight">Weather assistant</p>
            <p className="text-[11px] text-mute">{a.speaking ? "speaking…" : a.busy ? "thinking…" : "English · हिंदी · தமிழ்"}</p>
          </div>
        </div>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => {
              if (a.tts) a.stopSpeaking();
              a.setTts(!a.tts);
            }}
            className="grid size-10 place-items-center rounded-xl text-mute transition-colors hover:bg-tint/5 hover:text-fg"
            aria-label={a.tts ? "Turn spoken replies off" : "Turn spoken replies on"}
            aria-pressed={a.tts}
          >
            {a.tts ? <Volume2 className="size-[18px]" /> : <VolumeX className="size-[18px]" />}
          </button>
          <button
            type="button"
            onClick={a.reset}
            className="grid size-10 place-items-center rounded-xl text-mute transition-colors hover:bg-tint/5 hover:text-fg"
            aria-label="New conversation"
            title="New conversation"
          >
            <RotateCcw className="size-[18px]" />
          </button>
        </div>
      </div>

      <div ref={box} className="scrollbar-thin flex-1 space-y-4 overflow-y-auto px-4 py-5 sm:px-5" aria-live="polite">
        {a.messages.length === 0 && !a.process && <Empty />}
        <AnimatePresence initial={false}>
          {a.messages.map((m) => (
            <Bubble key={m.id} m={m} a={a} last={m.id === lastBot} />
          ))}
          {a.process && <ProcessCard key="process" a={a} />}
        </AnimatePresence>
        <div ref={end} />
      </div>

      <div className="border-t border-line bg-ink-950/40 p-3 sm:p-4">
        <div className="relative mb-3 overflow-hidden [mask-image:linear-gradient(to_right,transparent,black_6%,black_94%,transparent)]">
          <div className="flex w-max animate-marquee gap-2 hover:[animation-play-state:paused] motion-reduce:animate-none">
            {[...CHIPS, ...CHIPS].map((c, k) => (
              <button
                key={k}
                type="button"
                tabIndex={k >= CHIPS.length ? -1 : 0}
                aria-hidden={k >= CHIPS.length}
                disabled={a.busy}
                onClick={() => a.ask(c.q)}
                className="group flex shrink-0 items-center gap-2 rounded-full border border-line bg-ink-900/80 py-1.5 pl-1.5 pr-3.5 text-[13px] transition-colors hover:border-sky/40 hover:bg-ink-800 disabled:opacity-50"
              >
                <span className="rounded-full bg-tint/5 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-mute group-hover:text-sky">{c.tag}</span>
                {c.q}
              </button>
            ))}
          </div>
        </div>

        <form onSubmit={submit} className="flex items-end gap-2">
          <MicButton a={a} />
          <div className="flex flex-1 items-center gap-2 rounded-2xl border border-line bg-ink-900/80 p-1.5 pl-4 transition-colors focus-within:border-sky/50">
            <label htmlFor="q" className="sr-only">
              Ask about the weather
            </label>
            <input
              id="q"
              value={a.listening ? a.interim || "" : text}
              onChange={(e) => setText(e.target.value)}
              placeholder={a.listening ? "Listening…" : "Ask in English, हिंदी or தமிழ்"}
              className="h-10 min-w-0 flex-1 bg-transparent text-[15px] outline-none placeholder:text-mute/70"
              autoComplete="off"
            />
            {a.busy ? (
              <button type="button" onClick={a.stop} className="grid size-10 place-items-center rounded-xl bg-rose/15 text-rose transition-colors hover:bg-rose/25" aria-label="Stop this answer">
                <Square className="size-4 fill-current" />
              </button>
            ) : (
              <button
                type="submit"
                disabled={!text.trim()}
                className="grid size-10 place-items-center rounded-xl bg-fg text-ink-950 transition-[transform,opacity] hover:opacity-90 active:scale-95 disabled:opacity-30"
                aria-label="Send"
              >
                <ArrowUp className="size-[18px]" />
              </button>
            )}
          </div>
        </form>

        <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-mute">
          <Select label="Reply" value={a.replyLang} onChange={a.setReplyLang} options={[["auto", "same as question"], ["en", "English"], ["hi", "Hindi"], ["ta", "Tamil"]]} />
          <Select label="Mic" value={a.micLang} onChange={a.setMicLang} options={[["auto", "auto"], ["en", "English"], ["hi", "Hindi"], ["ta", "Tamil"]]} />
          <span className="ml-auto hidden font-mono text-[10.5px] sm:inline">
            {a.health?.asr ? (a.health.asr_model || "whisper").replace("openai/", "") : "browser mic"}
          </span>
        </div>
      </div>
    </div>
  );
}

function Select({ label, value, onChange, options }: { label: string; value: string; onChange: (v: string) => void; options: [string, string][] }) {
  return (
    <label className="flex items-center gap-1.5 rounded-lg border border-line bg-ink-900/70 px-2.5 py-1.5">
      <span>{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value)} className="cursor-pointer bg-transparent text-fg outline-none [&>option]:bg-ink-900">
        {options.map(([v, l]) => (
          <option key={v} value={v}>
            {l}
          </option>
        ))}
      </select>
    </label>
  );
}

function Empty() {
  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="grid h-full place-items-center text-center">
      <div className="max-w-sm">
        <div className="relative mx-auto mb-5 size-20">
          <div className="absolute inset-0 animate-pulse rounded-full bg-gradient-to-br from-sky/30 to-dusk/30 blur-xl" />
          <div className="relative grid size-full place-items-center rounded-full border border-line bg-ink-900">
            <Mic className="size-7 text-sky" aria-hidden="true" />
          </div>
        </div>
        <p className="font-display text-lg font-semibold">Ask about the weather</p>
        <p className="mt-2 text-sm text-mute">Type, tap a sample below, or hold the mic. Follow-ups can switch language and keep the city and day.</p>
      </div>
    </motion.div>
  );
}

function Bubble({ m, a, last }: { m: Msg; a: Assistant; last: boolean }) {
  const anim = { initial: { opacity: 0, y: 14, scale: 0.98 }, animate: { opacity: 1, y: 0, scale: 1 }, exit: { opacity: 0, scale: 0.98 }, transition: { type: "spring" as const, stiffness: 320, damping: 28 } };

  if (m.role === "user")
    return (
      <motion.div layout {...anim} className="flex justify-end">
        <div className="max-w-[85%] rounded-2xl rounded-br-md bg-gradient-to-br from-sky/25 to-dusk/25 px-4 py-2.5 ring-1 ring-tint/10">
          <p className="text-[15px] leading-relaxed">{m.text}</p>
          <p className="mt-1 text-right font-mono text-[10px] text-mute">
            {m.via}
            {m.heard && m.heard !== "auto" ? ` · heard ${LANG[m.heard] || m.heard}` : ""}
          </p>
        </div>
      </motion.div>
    );

  if (m.role === "note")
    return (
      <motion.div layout {...anim} className="rounded-xl border border-sun/20 bg-sun/5 px-4 py-2.5 text-sm text-sun/90">
        {m.text}
      </motion.div>
    );

  const d = m.data;
  const options = a.health?.dialects?.[d.reply_lang] || (d.reply_lang === "hi" ? ["standard", "bhojpuri", "haryanvi", "bambaiya"] : d.reply_lang === "ta" ? ["standard", "chennai", "kongu", "madurai", "nellai"] : []);
  return (
    <motion.div layout {...anim} className="flex justify-start">
      <div className="max-w-[92%] rounded-2xl rounded-bl-md border border-line bg-ink-850/90 px-4 py-3">
        <AnimatePresence mode="wait">
          <motion.p key={m.text} initial={{ opacity: 0, filter: "blur(4px)" }} animate={{ opacity: 1, filter: "blur(0px)" }} exit={{ opacity: 0 }} className="whitespace-pre-line text-[15px] leading-relaxed">
            {m.text}
          </motion.p>
        </AnimatePresence>
        <div className="mt-2.5 flex flex-wrap gap-1.5 font-mono text-[10.5px]">
          <span className={cn("rounded-md border px-1.5 py-0.5", LANG_TINT[d.lang] || "border-line text-mute")}>
            {LANG[d.lang] || d.lang} · {DIALECT[d.dialect] || d.dialect}
          </span>
          <span className="rounded-md border border-line px-1.5 py-0.5 text-mute">{d.mode}</span>
          <span className="rounded-md border border-line px-1.5 py-0.5 text-mute">{d.nlu?.intent}</span>
        </div>

        {d.speech_place?.status === "corrected" && (
          <p className="mt-2 text-xs text-aqua">
            Speech correction: heard “{d.speech_place.heard}” → {d.speech_place.canonical}
          </p>
        )}
        {d.speech_place?.status === "clarify" && (
          <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
            <span className="text-mute">Which city?</span>
            {d.speech_place.options.map((o) => (
              <button
                key={o.canonical}
                type="button"
                disabled={a.busy}
                onClick={() => a.ask(d.text, { via: "speech", heard: d.lang, choice: { canonical: o.canonical, label: o.names[d.lang] || o.canonical } })}
                className="rounded-full border border-sky/40 bg-sky/10 px-3 py-1.5 text-sky hover:bg-sky/20"
              >
                {o.names[d.reply_lang] || o.canonical}
              </button>
            ))}
          </div>
        )}

        {options.length > 1 && d.response_standard && last && <DialectPicker m={m} a={a} options={options} />}
        {m.rewrites.length > 0 && (
          <p className="mt-2 font-mono text-[11px] leading-relaxed text-mute">{m.rewrites.map((r) => `${r.from} → ${r.to}`).join("  ·  ")}</p>
        )}
      </div>
    </motion.div>
  );
}

function DialectPicker({ m, a, options }: { m: Extract<Msg, { role: "bot" }>; a: Assistant; options: string[] }) {
  const [pending, setPending] = useState<string | null>(null);
  return (
    <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-line pt-3">
      <span className="mr-1 text-[11px] text-mute">Reply dialect</span>
      {options.map((d) => {
        const on = m.dialect === d;
        return (
          <button
            key={d}
            type="button"
            disabled={!!pending}
            onClick={async () => {
              if (on) return;
              setPending(d);
              try {
                await a.restyle(m.id, d);
              } finally {
                setPending(null);
              }
            }}
            className={cn(
              "relative rounded-full px-2.5 py-1 text-[11.5px] transition-colors",
              on ? "text-ink-950" : "border border-line text-mute hover:border-sky/40 hover:text-fg",
            )}
            aria-pressed={on}
          >
            {on && <motion.span layoutId={`dpick-${m.id}`} className="absolute inset-0 rounded-full bg-sky" transition={{ type: "spring", stiffness: 400, damping: 30 }} />}
            <span className="relative flex items-center gap-1">
              {pending === d && <Loader2 className="size-3 animate-spin" />}
              {DIALECT[d] || d}
            </span>
          </button>
        );
      })}
    </div>
  );
}

function ProcessCard({ a }: { a: Assistant }) {
  const p = a.process!;
  const [sec, setSec] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setSec(Math.round((Date.now() - p.startedAt) / 1000)), 500);
    return () => clearInterval(t);
  }, [p.startedAt]);

  return (
    <motion.div layout initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} className="rounded-2xl border border-sky/20 bg-gradient-to-br from-sky/[0.06] to-dusk/[0.06] p-4">
      <div className="mb-3 flex items-center gap-2">
        {p.done ? <Check className="size-4 text-aqua" /> : <Loader2 className="size-4 animate-spin text-sky" />}
        <p className="text-sm font-semibold">{p.title}</p>
        <span className="ml-auto font-mono text-[11px] text-mute">{sec}s</span>
      </div>
      <ol className="space-y-1.5">
        {p.steps.map((s, i) => {
          const state = i < p.active ? "done" : i === p.active ? "now" : "wait";
          return (
            <motion.li key={s.t} initial={{ opacity: 0, x: -8 }} animate={{ opacity: state === "wait" ? 0.4 : 1, x: 0 }} transition={{ delay: i * 0.03 }} className="flex gap-2.5 text-[12.5px]">
              <span className={cn("mt-1.5 size-1.5 shrink-0 rounded-full", state === "done" ? "bg-aqua" : state === "now" ? "animate-pulse bg-sky" : "bg-mute/40")} />
              <span>
                <b className="font-medium">{s.t}</b>
                <span className="text-mute"> — {s.d}</span>
              </span>
            </motion.li>
          );
        })}
      </ol>
    </motion.div>
  );
}

function MicButton({ a }: { a: Assistant }) {
  const downAt = useRef(0);
  const disabled = a.busy || a.online !== "ready";

  return (
    <button
      type="button"
      disabled={disabled}
      aria-label={a.listening ? "Stop listening and send" : "Tap or hold to talk"}
      aria-pressed={a.listening}
      onPointerDown={(e) => {
        e.preventDefault();
        if (a.listening) {
          downAt.current = 0;
          a.stopMic();
          return;
        }
        downAt.current = e.timeStamp;
        a.startMic();
      }}
      onPointerUp={(e) => {
        // A quick tap keeps listening until the next tap; a long press sends on release.
        if (downAt.current && e.timeStamp - downAt.current >= 800) a.stopMic();
        downAt.current = 0;
      }}
      className={cn(
        "relative grid size-[52px] shrink-0 place-items-center rounded-2xl transition-colors disabled:opacity-40",
        a.listening ? "bg-rose text-ink-950" : "bg-gradient-to-br from-sky to-dusk text-ink-950 hover:brightness-110",
      )}
    >
      {a.listening && <span className="absolute inset-0 animate-ping rounded-2xl bg-rose/40" />}
      <Mic className="relative size-5" />
    </button>
  );
}
