import { motion } from "framer-motion";
import { ArrowUp, CloudSun } from "lucide-react";

export function Footer() {
  return (
    <footer className="relative overflow-hidden border-t border-line px-4 pb-10 pt-24 sm:px-6">
      <div aria-hidden="true" className="absolute inset-x-0 bottom-0 -z-10 h-80 bg-[radial-gradient(ellipse_at_bottom,rgba(167,139,250,0.15),transparent_65%)]" />
      <motion.div initial={{ opacity: 0, y: 30 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} className="mx-auto max-w-6xl text-center">
        <p className="font-display text-[clamp(2.2rem,6vw,4.5rem)] font-semibold leading-none tracking-tight">
          <span className="grad-text">आज मौसम कैसा है?</span>
        </p>
        <p className="mt-3 font-display text-[clamp(1.4rem,3.5vw,2.4rem)] font-semibold text-mute">இன்னைக்கு வானிலை எப்படி?</p>
        <a href="#assistant" className="mt-10 inline-flex h-12 items-center gap-2 rounded-full bg-fg px-6 text-sm font-semibold text-ink-950 hover:opacity-90">
          Ask it yourself
        </a>
      </motion.div>

      <div className="mx-auto mt-20 flex max-w-6xl flex-col gap-6 border-t border-line pt-8 text-xs text-mute md:flex-row md:items-center md:justify-between">
        <div className="flex items-center gap-2.5">
          <CloudSun className="size-4 text-sun" aria-hidden="true" />
          <span>NLP Weather AI · RV University, School of Computer Science and Engineering</span>
        </div>
        <p className="max-w-xl leading-relaxed">
          Data:{" "}
          <a className="underline underline-offset-2 hover:text-fg" href="https://github.com/alexa/massive" target="_blank" rel="noopener">
            MASSIVE
          </a>{" "}
          (CC BY 4.0) · Models:{" "}
          <a className="underline underline-offset-2 hover:text-fg" href="https://huggingface.co/google/muril-base-cased" target="_blank" rel="noopener">
            MuRIL
          </a>
          ,{" "}
          <a className="underline underline-offset-2 hover:text-fg" href="https://huggingface.co/openai/whisper-small" target="_blank" rel="noopener">
            Whisper
          </a>{" "}
          · Weather by{" "}
          <a className="underline underline-offset-2 hover:text-fg" href="https://open-meteo.com/" target="_blank" rel="noopener">
            Open-Meteo.com
          </a>{" "}
          (CC BY 4.0) · Routes by{" "}
          <a className="underline underline-offset-2 hover:text-fg" href="https://project-osrm.org/" target="_blank" rel="noopener">
            OSRM
          </a>
          , map data ©{" "}
          <a className="underline underline-offset-2 hover:text-fg" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">
            OpenStreetMap
          </a>{" "}
          contributors
        </p>
        <a href="#top" aria-label="Back to top" className="grid size-10 place-items-center self-start rounded-xl border border-line hover:bg-tint/5 md:self-auto">
          <ArrowUp className="size-4" />
        </a>
      </div>
    </footer>
  );
}
