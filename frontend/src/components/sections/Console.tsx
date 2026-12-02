import { motion } from "framer-motion";
import { Play, Square } from "lucide-react";
import type { Demo } from "@/hooks/useDemo";
import { Chat } from "@/components/console/Chat";
import { Inspector } from "@/components/console/Inspector";
import type { Assistant } from "@/hooks/useAssistant";
import { SectionHead } from "./SectionHead";

export function Console({ a, demo }: { a: Assistant; demo: Demo }) {
  return (
    <section id="assistant" className="relative scroll-mt-20 px-4 py-24 sm:px-6">
      <div aria-hidden="true" className="absolute inset-x-0 top-0 -z-10 h-[600px] bg-[radial-gradient(ellipse_at_top,rgba(56,189,248,0.10),transparent_60%)]" />
      <SectionHead
        eyebrow="Live assistant"
        title={
          <>
            Talk to it. <span className="grad-text">Watch it think.</span>
          </>
        }
      >
        Every answer shows what was detected, which slots were new or carried over from the last turn, and the live forecast it is based on.
      </SectionHead>

      <motion.div initial={{ opacity: 0, y: 10 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} className="-mt-4 mb-10 flex justify-center">
        <button
          type="button"
          onClick={demo.playing ? demo.exit : demo.start}
          disabled={a.online !== "ready" && !demo.playing}
          className="group relative inline-flex h-12 items-center gap-3 overflow-hidden rounded-full border border-sky/30 bg-sky/10 pl-2 pr-5 text-sm font-semibold text-fg transition-colors hover:bg-sky/15 disabled:opacity-40"
        >
          <span className="grid size-8 place-items-center rounded-full bg-gradient-to-br from-sky to-dusk text-ink-950">
            {demo.playing ? <Square className="size-3.5 fill-current" /> : <Play className="size-3.5 translate-x-px fill-current" />}
          </span>
          {demo.playing ? "Stop guided demo" : "Play guided demo"}
          {!demo.playing && <span className="font-mono text-[11px] font-normal text-mute">8 turns · 3 languages</span>}
          <span aria-hidden="true" className="absolute inset-y-0 -left-full w-1/3 -skew-x-12 animate-shine bg-gradient-to-r from-transparent via-tint/10 to-transparent motion-reduce:hidden" />
        </button>
      </motion.div>

      {a.online === "offline" && (
        <div className="mx-auto mb-6 max-w-3xl rounded-2xl border border-rose/30 bg-rose/5 px-5 py-4 text-sm text-rose">
          The Python server is not reachable. Start it with <code className="font-mono">python scripts/serve.py</code> and reload.
        </div>
      )}

      {a.health?.nlu_fallback && (
        <div className="mx-auto mb-6 max-w-3xl rounded-2xl border border-sun/30 bg-sun/5 px-5 py-4 text-sm text-sun/90">
          Running on the rule-based NLU because the MuRIL model could not be loaded: <span className="font-mono text-xs">{a.health.nlu_fallback}</span>
        </div>
      )}

      <motion.div
        initial={{ opacity: 0, y: 40 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, margin: "-120px 0px" }}
        transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
        id="console"
        className="mx-auto grid max-w-6xl scroll-mt-24 gap-4 lg:grid-cols-[1.25fr_1fr]"
      >
        <Chat a={a} />
        <Inspector a={a} />
      </motion.div>
    </section>
  );
}
