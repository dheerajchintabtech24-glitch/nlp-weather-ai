import { motion, useScroll, useSpring } from "framer-motion";
import { AudioLines, Brain, CloudSun, Database, Ear, Languages, MapPinned, MessageSquareText, ScanText, Volume2, type LucideIcon } from "lucide-react";
import { useRef } from "react";
import { SectionHead } from "./SectionHead";

const STAGES: { icon: LucideIcon; t: string; d: string; tag: string }[] = [
  { icon: Ear, t: "Speech recognition", d: "Whisper-small runs locally on the CPU. Latin output that looks like romanised Hindi or Tamil is decoded again with that language forced.", tag: "voice only" },
  { icon: ScanText, t: "Language identification", d: "Share of Devanagari, Tamil and Latin letters, plus romanised cue words like mausam and mazhai, so Hinglish is not read as English.", tag: "script" },
  { icon: Languages, t: "Dialect identification", d: "Linear SVM on character 1–5-grams and word 1–2-grams, limited to the detected language: a Hindi sentence is never labelled Kongu.", tag: "macro-F1 0.913" },
  { icon: Brain, t: "Intent + slot tagging", d: "MuRIL with a learned mix of all 13 layers, because the released last layer is nearly degenerate. One head for intent, one for BIO slots.", tag: "237.6M params" },
  { icon: MapPinned, t: "Canonicalisation", d: "A 51-place gazetteer with historic names (Madras, Kovai, Banaras), day offsets, and कल resolved by tense. Tamil stems are chosen by lookup.", tag: "symbols" },
  { icon: Database, t: "Conversation state", d: "Holds only symbols, never words. A follow-up copies the last slots and overwrites the new ones, whatever language it is in.", tag: "JGA 80.7%" },
  { icon: CloudSun, t: "Weather grounding", d: "Open-Meteo forecast, with its geocoder for places outside the gazetteer. Every number in the reply comes from this payload.", tag: "live data" },
  { icon: MessageSquareText, t: "Dialect reply", d: "A template answer is rewritten into the dialect you spoke, longest phrase first, numbers untouched. Regenerate it in any other dialect.", tag: "≥ 0.45 conf" },
  { icon: AudioLines, t: "Sound-alike city repair", d: "For speech only: a place Whisper misspelt is matched by sound. If two cities tie, it asks instead of guessing.", tag: "7 → 13 of 16" },
  { icon: Volume2, t: "Neural voice", d: "The reply is spoken in the language of the question by a neural voice.", tag: "en · hi · ta" },
];

export function Pipeline() {
  const ref = useRef<HTMLOListElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start 70%", "end 60%"] });
  const progress = useSpring(scrollYProgress, { stiffness: 120, damping: 30 });

  return (
    <section id="pipeline" className="relative scroll-mt-20 px-4 py-28 sm:px-6">
      <SectionHead
        eyebrow="Pipeline"
        title={
          <>
            Ten stages, <span className="grad-text">one turn.</span>
          </>
        }
      >
        Every typed or spoken question passes through the same chain. After canonicalisation, nothing downstream sees a word of any language.
      </SectionHead>

      <ol ref={ref} className="relative mx-auto max-w-4xl">
        <span aria-hidden="true" className="absolute bottom-0 left-[27px] top-0 w-px bg-line md:left-1/2" />
        <motion.span aria-hidden="true" style={{ scaleY: progress }} className="absolute bottom-0 left-[27px] top-0 w-px origin-top bg-gradient-to-b from-sky via-dusk to-sun md:left-1/2" />
        {STAGES.map((s, i) => {
          const right = i % 2 === 1;
          const Icon = s.icon;
          return (
            <li key={s.t} className="relative grid grid-cols-[56px_1fr] gap-4 py-5 md:grid-cols-[1fr_56px_1fr] md:gap-8">
              <motion.div
                initial={{ opacity: 0, x: right ? 40 : -40 }}
                whileInView={{ opacity: 1, x: 0 }}
                viewport={{ once: true, margin: "-60px 0px" }}
                transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
                className={`col-start-2 row-start-1 ${right ? "md:col-start-3" : "md:col-start-1 md:text-right"}`}
              >
                <div className="glass group rounded-2xl p-5 transition-colors hover:border-sky/30">
                  <div className={`flex items-center gap-2 ${right ? "" : "md:justify-end"}`}>
                    <span className="font-mono text-[11px] text-mute">{String(i + 1).padStart(2, "0")}</span>
                    <span className="rounded-full bg-sky/10 px-2 py-0.5 font-mono text-[10px] text-sky">{s.tag}</span>
                  </div>
                  <h3 className="mt-2 font-display text-lg font-semibold">{s.t}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-mute">{s.d}</p>
                </div>
              </motion.div>
              <motion.div
                initial={{ scale: 0.4, opacity: 0 }}
                whileInView={{ scale: 1, opacity: 1 }}
                viewport={{ once: true, margin: "-60px 0px" }}
                transition={{ type: "spring", stiffness: 260, damping: 18 }}
                className="col-start-1 row-start-1 flex items-start justify-center md:col-start-2"
              >
                <span className="relative z-10 mt-4 grid size-14 place-items-center rounded-2xl border border-line bg-ink-900 shadow-[0_0_30px_-8px_rgba(56,189,248,0.5)]">
                  <Icon className="size-5 text-sky" aria-hidden="true" />
                </span>
              </motion.div>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
