import { AnimatePresence, motion, useMotionValueEvent, useScroll } from "framer-motion";
import { CloudSun, Menu, Moon, Sun, X } from "lucide-react";
import { useState } from "react";
import type { Assistant } from "@/hooks/useAssistant";
import type { Theme } from "@/hooks/useTheme";
import { cn } from "@/lib/utils";

const LINKS = [
  ["Assistant", "#assistant"],
  ["Pipeline", "#pipeline"],
  ["Dialects", "#dialects"],
  ["Results", "#results"],
] as const;

export function Nav({ a, theme, toggle }: { a: Assistant; theme: Theme; toggle: () => void }) {
  const { scrollY, scrollYProgress } = useScroll();
  const [solid, setSolid] = useState(false);
  const [open, setOpen] = useState(false);
  useMotionValueEvent(scrollY, "change", (v) => setSolid(v > 24));

  const status =
    a.online === "ready"
      ? a.health?.nlu_fallback
        ? { dot: "bg-sun", text: "rule NLU (fallback)" }
        : { dot: "bg-aqua", text: a.health?.nlu?.startsWith("muril") ? "MuRIL ready" : a.health?.nlu || "ready" }
      : a.online === "loading"
        ? { dot: "bg-sun animate-pulse", text: "loading model" }
        : a.online === "offline"
          ? { dot: "bg-rose", text: "server offline" }
          : { dot: "bg-mute animate-pulse", text: "connecting" };

  return (
    <motion.header
      initial={{ y: -24, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
      className="fixed inset-x-0 top-0 z-50 px-3 pt-3 sm:px-6"
    >
      <nav
        className={cn(
          "mx-auto flex max-w-6xl items-center justify-between rounded-2xl px-4 py-2.5 transition-colors duration-300",
          solid ? "glass shadow-[0_10px_40px_-20px_rgba(0,0,0,0.8)]" : "border border-transparent",
        )}
        aria-label="Main"
      >
        <a href="#top" className="flex items-center gap-2.5 font-display text-[15px] font-semibold tracking-tight">
          <span className="grid size-8 place-items-center rounded-xl bg-gradient-to-br from-sky/30 to-dusk/30 ring-1 ring-tint/10">
            <CloudSun className="size-[18px] text-sun" aria-hidden="true" />
          </span>
          NLP Weather AI
        </a>
        <div className="hidden items-center gap-1 md:flex">
          {LINKS.map(([label, href]) => (
            <a key={href} href={href} className="rounded-lg px-3 py-2 text-sm text-mute transition-colors hover:bg-tint/5 hover:text-fg">
              {label}
            </a>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <span className="hidden items-center gap-2 rounded-full border border-line bg-ink-900/70 px-3 py-1.5 font-mono text-[11px] text-mute sm:inline-flex" aria-live="polite">
            <span className={cn("size-1.5 rounded-full", status.dot)} />
            {status.text}
          </span>
          <button
            type="button"
            onClick={toggle}
            className="relative grid size-10 place-items-center overflow-hidden rounded-xl border border-line text-mute transition-colors hover:bg-tint/5 hover:text-fg"
            aria-label={theme === "light" ? "Switch to dark theme" : "Switch to light theme"}
            title={theme === "light" ? "Dark theme" : "Light theme"}
          >
            <AnimatePresence mode="wait" initial={false}>
              <motion.span
                key={theme}
                initial={{ y: 18, rotate: -90, opacity: 0 }}
                animate={{ y: 0, rotate: 0, opacity: 1 }}
                exit={{ y: -18, rotate: 90, opacity: 0 }}
                transition={{ duration: 0.25 }}
              >
                {theme === "light" ? <Moon className="size-[18px]" /> : <Sun className="size-[18px] text-sun" />}
              </motion.span>
            </AnimatePresence>
          </button>
          <button
            type="button"
            className="grid size-10 place-items-center rounded-xl text-mute hover:bg-tint/5 md:hidden"
            aria-label={open ? "Close menu" : "Open menu"}
            aria-expanded={open}
            onClick={() => setOpen((o) => !o)}
          >
            {open ? <X className="size-5" /> : <Menu className="size-5" />}
          </button>
        </div>
      </nav>
      {open && (
        <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="glass mx-auto mt-2 max-w-6xl rounded-2xl p-2 md:hidden">
          {LINKS.map(([label, href]) => (
            <a key={href} href={href} onClick={() => setOpen(false)} className="block rounded-xl px-4 py-3 text-sm text-fg/90 hover:bg-tint/5">
              {label}
            </a>
          ))}
        </motion.div>
      )}
      <motion.div style={{ scaleX: scrollYProgress }} className="fixed inset-x-0 top-0 h-[2px] origin-left bg-gradient-to-r from-sky via-dusk to-sun" />
    </motion.header>
  );
}
