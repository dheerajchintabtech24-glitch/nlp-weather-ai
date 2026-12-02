import { AnimatePresence, motion, useScroll, useTransform } from "framer-motion";
import { ArrowDown, ArrowRight, Mic } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { AuroraHero, ShineBadge } from "@/components/ui/aurora-hero";

const WORDS = [
  { text: "in English.", cls: "text-sky" },
  { text: "हिंदी में।", cls: "text-sun" },
  { text: "தமிழில்.", cls: "text-dusk" },
  { text: "भोजपुरी में।", cls: "text-sun" },
  { text: "கொங்கு தமிழ்ல.", cls: "text-dusk" },
];

// A three-turn conversation that switches language every turn while the state carries over.
const DEMO = [
  { who: "you", lang: "hi", text: "बेंगलुरु में कल मौसम कैसा रहेगा?", tag: "Hindi" },
  { who: "ai", text: "weather_query → place=Bengaluru, date=tomorrow" },
  { who: "you", lang: "ta", text: "சென்னையில்?", tag: "Tamil follow-up" },
  { who: "ai", text: "follow-up → place=Chennai, date=tomorrow (carried)" },
  { who: "you", lang: "en", text: "and the day after?", tag: "English follow-up" },
  { who: "ai", text: "follow-up → place=Chennai (carried), date=+2" },
];

const ease = [0.22, 1, 0.36, 1] as const;

export function Hero() {
  const [i, setI] = useState(0);
  const ref = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start start", "end start"] });
  const y = useTransform(scrollYProgress, [0, 1], [0, 140]);
  const fade = useTransform(scrollYProgress, [0, 0.7], [1, 0]);

  useEffect(() => {
    const t = setInterval(() => setI((n) => (n + 1) % WORDS.length), 3000);
    return () => clearInterval(t);
  }, []);

  return (
    <div id="top" ref={ref}>
      <AuroraHero>
        <motion.div style={{ y, opacity: fade }} className="mx-auto grid w-full max-w-6xl items-center gap-14 lg:grid-cols-[1.15fr_0.85fr]">
          <div className="flex flex-col items-center text-center lg:items-start lg:text-left">
            <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6, ease, delay: 0.1 }}>
              <ShineBadge>MuRIL · Whisper · Open-Meteo · 7 dialects</ShineBadge>
            </motion.div>

            <h1 className="mt-7 font-display text-[clamp(2.6rem,7vw,5.4rem)] font-semibold leading-[1.02] tracking-tight">
              <motion.span className="block" initial={{ opacity: 0, y: 30, filter: "blur(8px)" }} animate={{ opacity: 1, y: 0, filter: "blur(0px)" }} transition={{ duration: 0.8, ease, delay: 0.2 }}>
                Ask the sky
              </motion.span>
              <span className="relative block h-[1.15em] overflow-hidden" aria-live="polite">
                <AnimatePresence mode="wait">
                  <motion.span
                    key={i}
                    className={`absolute inset-x-0 lg:left-0 lg:right-auto ${WORDS[i].cls}`}
                    initial={{ y: "100%", opacity: 0, filter: "blur(6px)" }}
                    animate={{ y: "0%", opacity: 1, filter: "blur(0px)" }}
                    exit={{ y: "-100%", opacity: 0, filter: "blur(6px)" }}
                    transition={{ duration: 0.55, ease }}
                  >
                    {WORDS[i].text}
                  </motion.span>
                </AnimatePresence>
              </span>
            </h1>

            <motion.p
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.7, ease, delay: 0.45 }}
              className="mt-6 max-w-xl text-pretty text-base leading-7 text-mute sm:text-lg"
            >
              A weather assistant that understands standard Hindi and Tamil, seven regional dialects and English, by text or voice. Switch language
              mid-conversation and it still remembers the city and the day.
            </motion.p>

            <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7, ease, delay: 0.6 }} className="mt-9 flex flex-wrap items-center justify-center gap-3 lg:justify-start">
              <a
                href="#assistant"
                className="group inline-flex h-12 items-center gap-2 rounded-full bg-fg px-6 text-sm font-semibold text-ink-950 transition-[transform,opacity] hover:opacity-90 active:scale-[0.97]"
              >
                <Mic className="size-4" aria-hidden="true" />
                Try the assistant
                <ArrowRight className="size-4 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
              </a>
              <a href="#pipeline" className="inline-flex h-12 items-center rounded-full border border-line bg-ink-900/60 px-6 text-sm font-medium backdrop-blur transition-colors hover:bg-tint/5 active:scale-[0.97]">
                How it works
              </a>
            </motion.div>

            <motion.dl
              initial="hidden"
              animate="show"
              variants={{ show: { transition: { staggerChildren: 0.08, delayChildren: 0.8 } } }}
              className="mt-12 grid w-full max-w-lg grid-cols-3 gap-6 border-t border-line pt-6"
            >
              {[
                ["97.3%", "weather intent"],
                ["80.7%", "follow-up JGA"],
                ["10", "dialect labels"],
              ].map(([n, l]) => (
                <motion.div key={l} variants={{ hidden: { opacity: 0, y: 10 }, show: { opacity: 1, y: 0 } }}>
                  <dt className="sr-only">{l}</dt>
                  <dd className="font-display text-2xl font-semibold sm:text-3xl">{n}</dd>
                  <dd className="mt-1 text-xs text-mute">{l}</dd>
                </motion.div>
              ))}
            </motion.dl>
          </div>

          <HeroConversation />
        </motion.div>

        <a href="#assistant" aria-label="Scroll to the assistant" className="absolute bottom-8 left-1/2 hidden -translate-x-1/2 text-mute sm:block">
          <motion.span animate={{ y: [0, 8, 0] }} transition={{ repeat: Infinity, duration: 2.2 }} className="block">
            <ArrowDown className="size-5" />
          </motion.span>
        </a>
      </AuroraHero>
    </div>
  );
}

function HeroConversation() {
  const [shown, setShown] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setShown((n) => (n >= DEMO.length + 3 ? 0 : n + 1)), 1100);
    return () => clearInterval(t);
  }, []);
  const visible = DEMO.slice(0, Math.min(shown, DEMO.length));

  return (
    <motion.div
      initial={{ opacity: 0, y: 40, rotateX: 12 }}
      animate={{ opacity: 1, y: 0, rotateX: 0 }}
      transition={{ duration: 1, ease, delay: 0.5 }}
      className="relative mx-auto w-full max-w-md [perspective:1200px]"
      aria-hidden="true"
    >
      <div className="absolute -inset-6 -z-10 rounded-[2rem] bg-gradient-to-br from-sky/20 via-dusk/10 to-sun/10 blur-2xl" />
      <div className="glass overflow-hidden rounded-3xl shadow-[0_30px_80px_-30px_rgba(0,0,0,0.9)]">
        <div className="flex items-center justify-between border-b border-line px-5 py-3">
          <span className="eyebrow">example conversation</span>
          <span className="flex gap-1.5">
            <i className="size-2 rounded-full bg-rose/70" />
            <i className="size-2 rounded-full bg-sun/70" />
            <i className="size-2 rounded-full bg-aqua/70" />
          </span>
        </div>
        <div className="flex h-[340px] flex-col justify-end gap-2.5 overflow-hidden p-5 [mask-image:linear-gradient(to_bottom,transparent,black_18%)]">
          <AnimatePresence initial={false}>
            {visible.map((m, k) => (
              <motion.div
                key={`${k}-${m.text}`}
                layout
                initial={{ opacity: 0, y: 16, scale: 0.96 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                exit={{ opacity: 0 }}
                transition={{ type: "spring", stiffness: 260, damping: 24 }}
                className={m.who === "you" ? "self-end" : "self-start"}
              >
                {m.who === "you" ? (
                  <div className="max-w-[16rem] rounded-2xl rounded-br-md bg-gradient-to-br from-sky/25 to-dusk/25 px-3.5 py-2 text-sm ring-1 ring-tint/10">
                    <span className="block text-[10px] font-mono uppercase tracking-wider text-mute">{m.tag}</span>
                    {m.text}
                  </div>
                ) : (
                  <div className="max-w-[17rem] rounded-2xl rounded-bl-md border border-line bg-ink-800/80 px-3.5 py-2 font-mono text-[12px] text-fg/90">{m.text}</div>
                )}
              </motion.div>
            ))}
          </AnimatePresence>
        </div>
        <div className="flex flex-wrap gap-1.5 border-t border-line px-5 py-3 font-mono text-[10.5px]">
          <span className="text-mute">state:</span>
          {["intent=weather", shown >= 3 ? "place=Chennai" : "place=Bengaluru", shown >= 5 ? "date=+2" : "date=+1"].map((s) => (
            <motion.span key={s} layout initial={{ opacity: 0, scale: 0.8 }} animate={{ opacity: 1, scale: 1 }} className="rounded-md bg-aqua/10 px-1.5 py-0.5 text-aqua">
              {s}
            </motion.span>
          ))}
        </div>
      </div>
    </motion.div>
  );
}
