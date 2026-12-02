import { AnimatePresence, motion } from "framer-motion";
import { Mic } from "lucide-react";
import { useEffect, useRef } from "react";
import type { Assistant } from "@/hooks/useAssistant";

export function ListenOverlay({ a }: { a: Assistant }) {
  const orb = useRef<HTMLDivElement>(null);

  // The orb breathes with the microphone level (no React re-render per frame).
  useEffect(() => {
    if (!a.listening) return;
    let raf = 0;
    let s = 1;
    const loop = () => {
      const target = 1 + a.micLevel() * 0.6;
      s += (target - s) * 0.2;
      orb.current?.style.setProperty("--s", s.toFixed(3));
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [a.listening, a.micLevel]);

  return (
    <AnimatePresence>
      {a.listening && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-[60] grid place-items-center bg-ink-950/80 backdrop-blur-md"
          role="dialog"
          aria-label="Listening"
          onClick={() => a.stopMic()}
        >
          <div className="flex flex-col items-center px-6 text-center">
            <div ref={orb} className="relative grid size-48 place-items-center [--s:1]">
              {[0, 1, 2].map((i) => (
                <motion.span
                  key={i}
                  className="absolute inset-0 rounded-full border border-sky/40"
                  animate={{ scale: [1, 1.8], opacity: [0.6, 0] }}
                  transition={{ repeat: Infinity, duration: 2.4, delay: i * 0.8, ease: "easeOut" }}
                />
              ))}
              <span className="absolute inset-6 rounded-full bg-gradient-to-br from-sky/50 via-dusk/40 to-sun/30 blur-2xl transition-transform duration-75" style={{ transform: "scale(var(--s))" }} />
              <span className="relative grid size-24 place-items-center rounded-full bg-gradient-to-br from-sky to-dusk text-ink-950 shadow-[0_0_60px_rgba(56,189,248,0.5)] transition-transform duration-75" style={{ transform: "scale(var(--s))" }}>
                <Mic className="size-9" />
              </span>
            </div>
            <p className="mt-10 font-display text-3xl font-semibold">Listening…</p>
            <p className="mt-2 max-w-sm text-sm text-mute">{a.interim || "Ask in English, हिंदी or தமிழ். Tap anywhere to send."}</p>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
