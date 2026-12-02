import { AnimatePresence, motion } from "framer-motion";
import { Loader2, Pause, Play, RotateCcw, SkipForward, X } from "lucide-react";
import type { Demo } from "@/hooks/useDemo";
import { cn } from "@/lib/utils";

/** Floating caption panel for the guided demo: which step, why it matters, and the controls. */
export function DemoTour({ demo }: { demo: Demo }) {
  const step = demo.index >= 0 ? demo.steps[demo.index] : null;
  const n = demo.steps.length;

  return (
    <AnimatePresence>
      {demo.active && (
        <motion.aside
          initial={{ opacity: 0, y: 40, scale: 0.96 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: 40, scale: 0.96 }}
          transition={{ type: "spring", stiffness: 260, damping: 26 }}
          className="fixed inset-x-3 bottom-3 z-50 mx-auto max-w-2xl sm:bottom-6"
          aria-label="Guided demo"
          aria-live="polite"
        >
          <div className="glass relative overflow-hidden rounded-3xl p-5 shadow-[0_24px_70px_-20px_rgba(0,0,0,0.6)] sm:p-6">
            <div aria-hidden="true" className="absolute -left-16 -top-20 size-56 rounded-full bg-gradient-to-br from-sky/25 to-dusk/20 blur-3xl" />

            <div className="relative flex items-center gap-1.5" role="progressbar" aria-valuemin={0} aria-valuemax={n} aria-valuenow={Math.max(0, demo.index + 1)}>
              {Array.from({ length: Math.max(n, 8) }).map((_, i) => (
                <span key={i} className="h-1 flex-1 overflow-hidden rounded-full bg-tint/10">
                  <motion.span
                    className="block h-full origin-left rounded-full bg-gradient-to-r from-sky to-dusk"
                    initial={false}
                    animate={{ scaleX: i < demo.index || demo.status === "done" ? 1 : i === demo.index ? (demo.phase === "reading" ? 1 : 0.45) : 0 }}
                    transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
                  />
                </span>
              ))}
            </div>

            <div className="relative mt-4 min-h-[92px]">
              <AnimatePresence mode="wait">
                {demo.status === "loading" || !step ? (
                  <motion.div key="loading" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="flex items-center gap-2 text-sm text-mute">
                    <Loader2 className="size-4 animate-spin" /> Preparing the demo…
                  </motion.div>
                ) : demo.status === "done" ? (
                  <motion.div key="done" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}>
                    <p className="eyebrow">demo complete</p>
                    <p className="mt-2 font-display text-xl font-semibold">{n} turns, three languages, one conversation.</p>
                    <p className="mt-1.5 text-sm text-mute">Scroll through the chat to see how each slot was carried from turn to turn.</p>
                  </motion.div>
                ) : (
                  <motion.div key={demo.index} initial={{ opacity: 0, x: 24 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -24 }} transition={{ duration: 0.35 }}>
                    <p className="eyebrow">
                      step {demo.index + 1} of {n} · {demo.status === "paused" ? "paused" : demo.phase === "asking" ? "asking" : "answered"}
                    </p>
                    <p className="mt-2 font-display text-lg font-semibold sm:text-xl">{step.title}</p>
                    <p className="mt-1 text-[15px] text-sky">“{step.text}”</p>
                    <p className="mt-2 text-sm leading-relaxed text-mute">{step.note}</p>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            <div className="relative mt-4 flex flex-wrap items-center gap-2">
              {demo.status === "done" ? (
                <>
                  <Btn onClick={demo.start} primary>
                    <RotateCcw className="size-4" /> Replay
                  </Btn>
                  <Btn onClick={demo.close}>
                    <X className="size-4" /> Close
                  </Btn>
                </>
              ) : (
                <>
                  <Btn onClick={demo.togglePause} primary disabled={demo.status === "loading"}>
                    {demo.status === "paused" ? <Play className="size-4" /> : <Pause className="size-4" />}
                    {demo.status === "paused" ? "Resume" : "Pause"}
                  </Btn>
                  <Btn onClick={demo.next} disabled={demo.status !== "running" || demo.phase !== "reading"}>
                    <SkipForward className="size-4" /> Next
                  </Btn>
                  <Btn onClick={demo.exit} className="ml-auto">
                    <X className="size-4" /> Exit demo
                  </Btn>
                </>
              )}
            </div>
          </div>
        </motion.aside>
      )}
    </AnimatePresence>
  );
}

function Btn({ children, onClick, primary, disabled, className }: { children: React.ReactNode; onClick: () => void; primary?: boolean; disabled?: boolean; className?: string }) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={cn(
        "inline-flex h-10 items-center gap-2 rounded-full px-4 text-sm font-medium transition-[opacity,transform,background-color] active:scale-[0.97] disabled:opacity-40",
        primary ? "bg-fg text-ink-950 hover:opacity-90" : "border border-line text-fg hover:bg-tint/5",
        className,
      )}
    >
      {children}
    </button>
  );
}
