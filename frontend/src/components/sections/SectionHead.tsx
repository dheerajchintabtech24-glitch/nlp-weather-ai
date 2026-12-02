import { motion } from "framer-motion";
import type { ReactNode } from "react";

export function SectionHead({ eyebrow, title, children }: { eyebrow: string; title: ReactNode; children?: ReactNode }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 24 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-80px 0px" }}
      transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
      className="mx-auto mb-12 max-w-2xl text-center"
    >
      <p className="eyebrow">{eyebrow}</p>
      <h2 className="mt-4 text-balance font-display text-[clamp(2rem,4.5vw,3.25rem)] font-semibold leading-[1.08] tracking-tight">{title}</h2>
      {children && <p className="mt-5 text-pretty text-base leading-7 text-mute">{children}</p>}
    </motion.div>
  );
}
