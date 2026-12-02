import { motion } from "framer-motion";
import { useState } from "react";
import { cn } from "@/lib/utils";
import { SectionHead } from "./SectionHead";

const GROUPS = {
  hi: {
    label: "Hindi",
    native: "हिंदी",
    tint: "from-sun/25 to-rose/10",
    accent: "text-sun",
    standard: "कल बलिया में बारिश होगी क्या?",
    items: [
      { name: "Bhojpuri-influenced", q: "काल्ह बलिया में बरखा होई का?", words: ["काल्ह = कल", "बरखा = बारिश", "होई = होगी"], f1: 0.97 },
      { name: "Haryanvi", q: "रोहतक म्ह आज मींह होवैगी के?", words: ["म्ह = में", "मींह = बारिश", "के = क्या"], f1: 0.99 },
      { name: "Bambaiya", q: "बेंगलुरु में बारिश होएगी क्या रे?", words: ["होएगी = होगी", "रे = particle"], f1: 0.97 },
    ],
  },
  ta: {
    label: "Tamil",
    native: "தமிழ்",
    tint: "from-dusk/25 to-sky/10",
    accent: "text-dusk",
    standard: "நாளை கோயம்புத்தூரில் மழை வருமா?",
    items: [
      { name: "Kongu", q: "நாளைக்கு கோவைல மழை வருமுங்களா?", words: ["கோவைல = spoken locative", "-ங்க = respect particle"], f1: 0.9 },
      { name: "Chennai", q: "இன்னிக்கு சென்னைல மழை வருமா?", words: ["இன்னிக்கு = today", "சென்னைல = in Chennai"], f1: 0.78 },
      { name: "Madurai", q: "மதுரைல இன்னைக்கு வானிலை எப்படிண்ணே?", words: ["இன்னைக்கு = today", "-ண்ணே = brother"], f1: 0.79 },
      { name: "Nellai", q: "ஏலே நெல்லைல இன்னைக்கு மழை வருமா?", words: ["ஏலே = hey", "நெல்லை = Tirunelveli"], f1: 0.86 },
    ],
  },
} as const;

export function Dialects() {
  const [lang, setLang] = useState<"hi" | "ta">("hi");
  const g = GROUPS[lang];

  return (
    <section id="dialects" className="relative scroll-mt-20 overflow-hidden px-4 py-28 sm:px-6">
      <SectionHead
        eyebrow="Dialects"
        title={
          <>
            It speaks <span className="grad-text">the way people talk.</span>
          </>
        }
      >
        Standard benchmarks only cover the written language. Seven regional varieties are understood here, and the answer comes back in the same dialect.
      </SectionHead>

      <div className="mx-auto mb-10 flex w-fit rounded-full border border-line bg-ink-900/70 p-1" role="tablist" aria-label="Language">
        {(["hi", "ta"] as const).map((k) => (
          <button
            key={k}
            role="tab"
            aria-selected={lang === k}
            onClick={() => setLang(k)}
            className={cn("relative rounded-full px-6 py-2.5 text-sm font-medium transition-colors", lang === k ? "text-ink-950" : "text-mute hover:text-fg")}
          >
            {lang === k && <motion.span layoutId="dtab" className="absolute inset-0 rounded-full bg-fg" transition={{ type: "spring", stiffness: 380, damping: 30 }} />}
            <span className="relative">
              {GROUPS[k].label} · {GROUPS[k].native}
            </span>
          </button>
        ))}
      </div>

      <div className="mx-auto max-w-6xl">
        <motion.div key={`std-${lang}`} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="mx-auto mb-6 max-w-xl rounded-2xl border border-dashed border-line px-5 py-4 text-center">
          <p className="eyebrow">standard {g.label}</p>
          <p className="mt-2 text-lg">{g.standard}</p>
        </motion.div>

        <motion.div
          key={lang}
          initial="hidden"
          animate="show"
          variants={{ show: { transition: { staggerChildren: 0.08 } } }}
          className={cn("grid gap-4", lang === "hi" ? "md:grid-cols-3" : "sm:grid-cols-2 lg:grid-cols-4")}
        >
          {g.items.map((d) => (
            <motion.article
              key={d.name}
              variants={{ hidden: { opacity: 0, y: 30, scale: 0.97 }, show: { opacity: 1, y: 0, scale: 1, transition: { type: "spring", stiffness: 200, damping: 22 } } }}
              whileHover={{ y: -6 }}
              className="glass group relative overflow-hidden rounded-3xl p-6"
            >
              <div aria-hidden="true" className={cn("absolute -right-10 -top-10 size-40 rounded-full bg-gradient-to-br opacity-60 blur-2xl transition-opacity group-hover:opacity-100", g.tint)} />
              <div className="relative">
                <div className="flex items-center justify-between">
                  <h3 className="font-display text-lg font-semibold">{d.name}</h3>
                  <span className={cn("font-mono text-xs", g.accent)}>F1 {d.f1.toFixed(2)}</span>
                </div>
                <p className="mt-4 text-[17px] leading-relaxed">{d.q}</p>
                <ul className="mt-4 flex flex-wrap gap-1.5">
                  {d.words.map((w) => (
                    <li key={w} className="rounded-md bg-tint/5 px-2 py-1 font-mono text-[11px] text-mute">
                      {w}
                    </li>
                  ))}
                </ul>
                <div className="mt-5 h-1 overflow-hidden rounded-full bg-tint/5">
                  <motion.div
                    className="h-full origin-left rounded-full bg-gradient-to-r from-sky to-dusk"
                    initial={{ scaleX: 0 }}
                    whileInView={{ scaleX: d.f1 }}
                    viewport={{ once: true }}
                    transition={{ duration: 1.1, ease: [0.22, 1, 0.36, 1] }}
                  />
                </div>
              </div>
            </motion.article>
          ))}
        </motion.div>
        <p className="mt-6 text-center text-xs text-mute">F1 is per-label dialect identification on the synthetic test set (n = 5,669). Dialect data are rewrites, so real-world scores are likely lower.</p>
      </div>
    </section>
  );
}
