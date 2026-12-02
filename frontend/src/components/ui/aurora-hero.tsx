// Adapted from "Aurora Hero" by sarmaasis on 21st.dev (Caliper UI).
// Changes: dark-only palette (sky / violet / amber instead of emerald / amber / rose), content passed as
// children instead of fixed copy props, a pointer-reactive spotlight, and Tailwind keyframes in place of the
// inline <style> block. The pointer easing, masked grid, film grain and reduced-motion handling are kept.
import { useEffect, useRef, type ReactNode } from "react";
import { cn } from "@/lib/utils";

export function AuroraHero({ children, className }: { children: ReactNode; className?: string }) {
  const root = useRef<HTMLElement>(null);

  // Pointer position eases into two CSS variables, so React never re-renders on move.
  useEffect(() => {
    const el = root.current;
    if (!el || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let raf = 0;
    let tx = 0.5,
      ty = 0.5,
      x = 0.5,
      y = 0.5;
    const move = (e: PointerEvent) => {
      const r = el.getBoundingClientRect();
      tx = (e.clientX - r.left) / r.width;
      ty = (e.clientY - r.top) / r.height;
    };
    const loop = () => {
      x += (tx - x) * 0.06;
      y += (ty - y) * 0.06;
      el.style.setProperty("--px", x.toFixed(3));
      el.style.setProperty("--py", y.toFixed(3));
      raf = requestAnimationFrame(loop);
    };
    el.addEventListener("pointermove", move);
    raf = requestAnimationFrame(loop);
    return () => {
      el.removeEventListener("pointermove", move);
      cancelAnimationFrame(raf);
    };
  }, []);

  return (
    <section
      ref={root}
      className={cn(
        "relative isolate flex min-h-[100svh] w-full items-center justify-center overflow-hidden bg-ink-950 px-4 pb-24 pt-32 text-fg [--px:0.5] [--py:0.5] sm:px-6",
        className,
      )}
    >
      <div aria-hidden="true" className="absolute inset-0 -z-10">
        <div
          className="absolute left-1/2 top-1/2 size-[44rem] rounded-full bg-sky-500/25 blur-[110px] animate-aur-a motion-reduce:animate-none"
          style={{ translate: "calc(-80% + var(--px) * 90px) calc(-70% + var(--py) * 60px)" }}
        />
        <div
          className="absolute left-1/2 top-1/2 size-[38rem] rounded-full bg-amber-400/15 blur-[110px] animate-aur-b motion-reduce:animate-none"
          style={{ translate: "calc(-10% - var(--px) * 70px) calc(-60% + var(--py) * 80px)" }}
        />
        <div
          className="absolute left-1/2 top-1/2 size-[34rem] rounded-full bg-violet-500/20 blur-[110px] animate-aur-c motion-reduce:animate-none"
          style={{ translate: "calc(-50% + var(--px) * 50px) calc(-10% - var(--py) * 50px)" }}
        />
        <div
          className="absolute inset-0"
          style={{
            background:
              "radial-gradient(600px circle at calc(var(--px) * 100%) calc(var(--py) * 100%), rgba(125,211,252,0.10), transparent 60%)",
          }}
        />
        <div className="grid-bg absolute inset-0 [mask-image:radial-gradient(ellipse_at_center,black,transparent_70%)]" />
        <div className="noise absolute inset-0 opacity-[0.16] mix-blend-overlay" />
        <div className="absolute inset-x-0 bottom-0 h-48 bg-gradient-to-b from-transparent to-ink-950" />
      </div>
      {children}
    </section>
  );
}

export function ShineBadge({ children }: { children: ReactNode }) {
  return (
    <span className="relative inline-flex items-center gap-2 overflow-hidden rounded-full border border-line bg-ink-900/60 px-3.5 py-1.5 text-xs font-medium text-fg/90 backdrop-blur">
      <span className="relative flex size-1.5">
        <span className="absolute inline-flex size-full animate-ping rounded-full bg-aqua opacity-70 motion-reduce:hidden" />
        <span className="relative inline-flex size-1.5 rounded-full bg-aqua" />
      </span>
      {children}
      <span
        aria-hidden="true"
        className="absolute inset-y-0 -left-full w-1/2 -skew-x-12 animate-shine bg-gradient-to-r from-transparent via-tint/10 to-transparent motion-reduce:hidden"
      />
    </span>
  );
}
