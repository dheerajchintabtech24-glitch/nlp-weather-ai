import { animate, motion, useInView, useMotionValue, useTransform } from "framer-motion";
import { useEffect, useRef } from "react";
import { SectionHead } from "./SectionHead";

// Figures from reports/nlu_eval_weather_*.md and reports/context_eval*.md (n = 1,543 and 4,500).
const SYSTEMS = [
  { name: "Rule baseline", frame: 64.3, intent: 86.7, span: 67.8, canon: 87.3, color: "bg-mute/50" },
  { name: "MuRIL, standard only", frame: 79.8, intent: 93.3, span: 76.3, canon: 92.7, color: "bg-sky/60" },
  { name: "MuRIL + dialect (deployed)", frame: 86.8, intent: 97.3, span: 81.1, canon: 94.9, color: "bg-gradient-to-r from-sky to-dusk" },
];

const JGA = [
  { c: "Same language, standard", v: 81.1 },
  { c: "Cross-lingual, standard", v: 77.8 },
  { c: "Same language, dialect", v: 81.6 },
  { c: "Cross-lingual, dialect", v: 81.4 },
  { c: "Perfect first turn", v: 95.2 },
  { c: "No conversation state", v: 6.7 },
];

function Count({ to, decimals = 1, suffix = "" }: { to: number; decimals?: number; suffix?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true, margin: "-60px 0px" });
  const mv = useMotionValue(0);
  const text = useTransform(mv, (v) => `${v.toFixed(decimals)}${suffix}`);
  useEffect(() => {
    if (!inView) return;
    const c = animate(mv, to, { duration: 1.6, ease: [0.22, 1, 0.36, 1] });
    return () => c.stop();
  }, [inView, mv, to]);
  return <motion.span ref={ref}>{text}</motion.span>;
}

export function Results() {
  return (
    <section id="results" className="relative scroll-mt-20 px-4 py-28 sm:px-6">
      <SectionHead
        eyebrow="Results"
        title={
          <>
            Measured, <span className="grad-text">not promised.</span>
          </>
        }
      >
        1,543 weather test sentences across English, Hindi, Tamil and their dialect rewrites, and 4,500 two-turn follow-ups that switch language or dialect.
      </SectionHead>

      <div className="mx-auto grid max-w-6xl gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { v: 97.3, s: "%", l: "Weather intent accuracy", sub: "deployed MuRIL" },
          { v: 86.8, s: "%", l: "Full frame accuracy", sub: "rules: 64.3%" },
          { v: 80.7, s: "%", l: "Follow-up joint goal accuracy", sub: "without state: 6.7%" },
          { v: 0.913, s: "", l: "Dialect ID macro-F1", sub: "10 labels", d: 3 },
        ].map((k, i) => (
          <motion.div
            key={k.l}
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ delay: i * 0.08, duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
            className="glass relative overflow-hidden rounded-3xl p-6"
          >
            <div aria-hidden="true" className="absolute -bottom-12 -right-12 size-36 rounded-full bg-sky/10 blur-2xl" />
            <p className="font-display text-5xl font-semibold tracking-tight">
              <Count to={k.v} decimals={k.d ?? 1} suffix={k.s} />
            </p>
            <p className="mt-3 text-sm font-medium">{k.l}</p>
            <p className="mt-1 font-mono text-[11px] text-mute">{k.sub}</p>
          </motion.div>
        ))}
      </div>

      <div className="mx-auto mt-4 grid max-w-6xl gap-4 lg:grid-cols-2">
        <motion.div initial={{ opacity: 0, y: 30 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} className="glass rounded-3xl p-6 sm:p-8">
          <h3 className="font-display text-xl font-semibold">Weather understanding</h3>
          <p className="mt-1 text-sm text-mute">Frame accuracy: intent and every canonical slot correct (n = 1,543).</p>
          <div className="mt-8 space-y-6">
            {SYSTEMS.map((s, i) => (
              <div key={s.name}>
                <div className="mb-2 flex items-baseline justify-between text-sm">
                  <span>{s.name}</span>
                  <span className="font-mono text-lg font-semibold">{s.frame}%</span>
                </div>
                <div className="h-3 overflow-hidden rounded-full bg-tint/5">
                  <motion.div
                    className={`h-full origin-left rounded-full ${s.color}`}
                    initial={{ scaleX: 0 }}
                    whileInView={{ scaleX: s.frame / 100 }}
                    viewport={{ once: true }}
                    transition={{ duration: 1.2, delay: i * 0.15, ease: [0.22, 1, 0.36, 1] }}
                  />
                </div>
                <p className="mt-1.5 font-mono text-[11px] text-mute">
                  intent {s.intent} · span F1 {s.span} · canon F1 {s.canon}
                </p>
              </div>
            ))}
          </div>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 30 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: 0.1 }} className="glass rounded-3xl p-6 sm:p-8">
          <h3 className="font-display text-xl font-semibold">Follow-ups across languages</h3>
          <p className="mt-1 text-sm text-mute">Joint goal accuracy of the deployed model (n = 4,500).</p>
          <div className="mt-8 flex h-56 items-end gap-2 sm:gap-3">
            {JGA.map((j, i) => (
              <div key={j.c} className="flex h-full flex-1 flex-col items-center justify-end gap-2">
                <span className="font-mono text-xs">{j.v}</span>
                <motion.div
                  className={`w-full origin-bottom rounded-t-lg ${j.v < 20 ? "bg-rose/60" : j.v > 90 ? "bg-aqua/70" : "bg-gradient-to-t from-sky/50 to-dusk/70"}`}
                  style={{ height: `${j.v}%` }}
                  initial={{ scaleY: 0 }}
                  whileInView={{ scaleY: 1 }}
                  viewport={{ once: true }}
                  transition={{ duration: 1, delay: i * 0.08, ease: [0.22, 1, 0.36, 1] }}
                />
              </div>
            ))}
          </div>
          <div className="mt-3 flex gap-2 sm:gap-3">
            {JGA.map((j) => (
              <p key={j.c} className="flex-1 text-center text-[10px] leading-tight text-mute sm:text-[11px]">
                {j.c}
              </p>
            ))}
          </div>
        </motion.div>
      </div>
    </section>
  );
}
