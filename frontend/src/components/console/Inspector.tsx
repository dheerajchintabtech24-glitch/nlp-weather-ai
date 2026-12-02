import { AnimatePresence, motion } from "framer-motion";
import { Calendar, Clock, MapPin, Tag } from "lucide-react";
import type { ReactNode } from "react";
import { PhoneWeather } from "@/components/console/PhoneWeather";
import { DialectMap } from "@/components/console/DialectMap";
import type { Assistant } from "@/hooks/useAssistant";
import type { AskResult } from "@/lib/api";
import { DIALECT, LANG, LANG_TINT, cn, prettyDate, prettyPlace } from "@/lib/utils";

export function Inspector({ a }: { a: Assistant }) {
  const r = a.latest;
  return (
    <div className="grid gap-4">
      <PhoneWeather r={r} />
      <DialectMap r={r} />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-1 xl:grid-cols-2">
        <Detected r={r} />
        <SlotPanel r={r} />
      </div>
      <SpeechPanel r={r} speaking={a.speaking} />
    </div>
  );
}

function Panel({ title, children, className, right }: { title: string; children: ReactNode; className?: string; right?: ReactNode }) {
  return (
    <section className={cn("glass rounded-3xl p-5", className)}>
      <div className="mb-4 flex items-center justify-between">
        <h3 className="eyebrow">{title}</h3>
        {right}
      </div>
      {children}
    </section>
  );
}

function Detected({ r }: { r: AskResult | null }) {
  const conf = r?.nlu?.intent_conf ?? 0;
  const scores = (r?.dialect_scores || []).slice(0, 5);
  return (
    <Panel title="Detected" right={r && <span className={cn("rounded-md border px-1.5 py-0.5 font-mono text-[10.5px]", LANG_TINT[r.lang])}>{LANG[r.lang] || r.lang}</span>}>
      <div className="flex items-center gap-4">
        <Ring value={conf} />
        <div className="min-w-0">
          <p className="truncate font-mono text-sm">{r?.nlu?.intent || "—"}</p>
          <p className="text-xs text-mute">intent confidence</p>
          <p className="mt-2 text-xs">
            mode <ModeTag mode={r?.mode} />
          </p>
        </div>
      </div>
      <div className="mt-5 space-y-2">
        {scores.length === 0 && <p className="text-xs text-mute">Dialect scores appear after the first question.</p>}
        {scores.map((s, k) => {
          const pct = Math.round(s.score * 100);
          const top = k === 0;
          return (
            <div key={s.dialect} className="grid grid-cols-[72px_1fr_36px] items-center gap-2 text-xs">
              <span className={top ? "text-fg" : "text-mute"}>{DIALECT[s.dialect] || s.dialect}</span>
              <span className="h-1.5 overflow-hidden rounded-full bg-tint/5">
                <motion.span
                  className={cn("block h-full origin-left rounded-full", top ? "bg-gradient-to-r from-sky to-dusk" : "bg-mute/40")}
                  initial={{ scaleX: 0 }}
                  animate={{ scaleX: Math.max(0.02, s.score) }}
                  transition={{ duration: 0.8, delay: k * 0.06, ease: [0.22, 1, 0.36, 1] }}
                />
              </span>
              <span className="text-right font-mono text-mute">{pct}%</span>
            </div>
          );
        })}
      </div>
    </Panel>
  );
}

function ModeTag({ mode }: { mode?: string }) {
  const cls = mode === "followup" ? "text-aqua bg-aqua/10" : mode === "continue" ? "text-sky bg-sky/10" : mode === "new" ? "text-sun bg-sun/10" : "text-mute bg-tint/5";
  return <span className={cn("ml-1 rounded px-1.5 py-0.5 font-mono text-[11px]", cls)}>{mode || "idle"}</span>;
}

function Ring({ value }: { value: number }) {
  const R = 26;
  const C = 2 * Math.PI * R;
  return (
    <div className="relative size-16 shrink-0">
      <svg viewBox="0 0 64 64" className="size-full -rotate-90" aria-hidden="true">
        <circle cx="32" cy="32" r={R} fill="none" stroke="rgba(148,163,209,0.15)" strokeWidth="5" />
        <motion.circle
          cx="32"
          cy="32"
          r={R}
          fill="none"
          stroke="url(#ring)"
          strokeWidth="5"
          strokeLinecap="round"
          strokeDasharray={C}
          initial={{ strokeDashoffset: C }}
          animate={{ strokeDashoffset: C * (1 - value) }}
          transition={{ duration: 1, ease: [0.22, 1, 0.36, 1] }}
        />
        <defs>
          <linearGradient id="ring" x1="0" x2="1">
            <stop offset="0" stopColor="#38bdf8" />
            <stop offset="1" stopColor="#a78bfa" />
          </linearGradient>
        </defs>
      </svg>
      <span className="absolute inset-0 grid place-items-center font-mono text-xs">{Math.round(value * 100)}%</span>
    </div>
  );
}

function SlotPanel({ r }: { r: AskResult | null }) {
  const s = r?.state?.slots || {};
  const prov = r?.provenance || {};
  const rows: [string, string, ReactNode][] = [
    ["place", prettyPlace(s.place), <MapPin key="p" className="size-3.5" />],
    ["date", prettyDate(s.date as never), <Calendar key="d" className="size-3.5" />],
    ["timeofday", s.timeofday || "—", <Clock key="t" className="size-3.5" />],
    ["descriptor", s.descriptor || "—", <Tag key="g" className="size-3.5" />],
  ];
  return (
    <Panel
      title="Conversation state"
      right={
        <span className="flex gap-2 font-mono text-[10px]">
          <span className="text-sun">● new</span>
          <span className="text-aqua">● carried</span>
        </span>
      }
    >
      <div className="grid grid-cols-2 gap-2">
        {rows.map(([k, v, icon]) => {
          const p = prov[k] || "empty";
          return (
            <motion.div
              key={k}
              layout
              className={cn(
                "relative overflow-hidden rounded-xl border px-3 py-2.5 transition-colors duration-500",
                p === "new" ? "border-sun/40 bg-sun/[0.06]" : p === "carried" ? "border-aqua/40 bg-aqua/[0.06]" : "border-line bg-ink-900/50",
              )}
            >
              <p className="flex items-center gap-1.5 text-[11px] text-mute">
                {icon}
                {k === "timeofday" ? "time" : k === "descriptor" ? "about" : k}
              </p>
              <AnimatePresence mode="wait">
                <motion.p key={`${v}-${p}`} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} className="mt-1 truncate text-sm font-medium">
                  {v}
                </motion.p>
              </AnimatePresence>
              {p !== "empty" && <span className={cn("absolute right-2 top-2 font-mono text-[9px] uppercase", p === "new" ? "text-sun" : "text-aqua")}>{p}</span>}
            </motion.div>
          );
        })}
      </div>
      <p className="mt-3 text-[11px] leading-relaxed text-mute">Only language-independent symbols are stored, so a Tamil follow-up can change a Hindi question.</p>
    </Panel>
  );
}

function SpeechPanel({ r, speaking }: { r: AskResult | null; speaking: boolean }) {
  return (
    <Panel title="Spoken reply" right={<Bars on={speaking} />}>
      {r?.speech_text ? (
        <>
          <p className="text-xs text-mute">
            {r.speech_dialect && r.speech_dialect !== "standard" ? `${DIALECT[r.speech_dialect]} wording · ` : ""}
            {LANG[r.speech_lang] || r.speech_lang} voice
          </p>
          <p className="mt-2 text-sm leading-relaxed">{r.speech_text}</p>
        </>
      ) : (
        <p className="text-sm text-mute">The voice follows the language of the question.</p>
      )}
    </Panel>
  );
}

function Bars({ on }: { on: boolean }) {
  return (
    <span className="flex h-4 items-end gap-[3px]" aria-hidden="true">
      {[0, 1, 2, 3, 4].map((i) => (
        <motion.i
          key={i}
          className="block w-[3px] rounded-full bg-sky"
          animate={on ? { height: ["20%", "100%", "35%", "80%", "20%"] } : { height: "20%" }}
          transition={on ? { repeat: Infinity, duration: 0.9, delay: i * 0.1 } : { duration: 0.3 }}
        />
      ))}
    </span>
  );
}
