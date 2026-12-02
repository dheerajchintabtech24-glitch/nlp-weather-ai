import { AnimatePresence, motion } from "framer-motion";
import { MapPin } from "lucide-react";
import india from "@svg-maps/india";
import type { AskResult } from "@/lib/api";
import { DIALECT, LANG, cn } from "@/lib/utils";

/*
 * Live dialect map. The base map (@svg-maps/india, CC BY 4.0) is a Mercator projection; calibrated against
 * state extents (Gujarat west edge 68.18°E at x=0, Arunachal east edge 97.41°E at x=611.9, Tamil Nadu south
 * tip 8.08°N at y=667.8), so a latitude/longitude lands within about a pixel of the drawn coastline.
 */
const PX_PER_DEG = 611.9 / (97.41 - 68.18);
const merc = (lat: number) => Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360));
const MERC_TOP = merc(37.08);
const PX_PER_MERC = (PX_PER_DEG * 180) / Math.PI;
export const project = (lat: number, lon: number) => ({ x: (lon - 68.18) * PX_PER_DEG, y: (MERC_TOP - merc(lat)) * PX_PER_MERC });

type Home = { key: string; lang: "hi" | "ta"; town: string; lat: number; lon: number; states: string[] };

// Where each variety is anchored on the map. Standard Hindi / Tamil are not regional; they sit at a
// central city only so they have a place to glow.
const HOMES: Home[] = [
  { key: "standard", lang: "hi", town: "Delhi", lat: 28.61, lon: 77.21, states: ["dl"] },
  { key: "bhojpuri", lang: "hi", town: "Ballia", lat: 25.76, lon: 84.15, states: ["br", "up"] },
  { key: "haryanvi", lang: "hi", town: "Rohtak", lat: 28.9, lon: 76.61, states: ["hr"] },
  { key: "bambaiya", lang: "hi", town: "Mumbai", lat: 19.08, lon: 72.88, states: ["mh"] },
  { key: "standard", lang: "ta", town: "Tiruchirappalli", lat: 10.79, lon: 78.7, states: ["tn", "py"] },
  { key: "chennai", lang: "ta", town: "Chennai", lat: 13.08, lon: 80.27, states: ["tn"] },
  { key: "kongu", lang: "ta", town: "Coimbatore", lat: 11.02, lon: 76.96, states: ["tn"] },
  { key: "madurai", lang: "ta", town: "Madurai", lat: 9.93, lon: 78.12, states: ["tn"] },
  { key: "nellai", lang: "ta", town: "Tirunelveli", lat: 8.71, lon: 77.76, states: ["tn"] },
];

// 4:3 camera per language; the map zooms between them.
const VIEW = {
  all: { x: -160, y: -2, w: 933, h: 700 },
  hi: { x: 10, y: 135, w: 480, h: 360 },
  ta: { x: 100, y: 515, w: 250, h: 187.5 },
};

export function DialectMap({ r }: { r: AskResult | null }) {
  const lang = r?.lang === "hi" || r?.lang === "ta" ? r.lang : null;
  const view = VIEW[lang ?? "all"];
  const unit = view.w / 100; // sizes scale with the zoom so dots and text keep their on-screen size
  const scores = new Map((r?.dialect_scores || []).map((s) => [s.dialect, s.score]));
  const top = lang ? HOMES.find((h) => h.lang === lang && h.key === r!.dialect) : undefined;
  const lit = new Set(top && top.key !== "standard" ? top.states : []);

  const place = r?.weather?.place;
  const city = place?.lat != null && place?.lon != null && place.lat > 5 && place.lat < 38 && place.lon > 67 && place.lon < 98 ? project(place.lat, place.lon) : null;
  const from = top ? project(top.lat, top.lon) : null;

  return (
    <section className="glass relative overflow-hidden rounded-3xl p-5">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h3 className="eyebrow">Dialect map</h3>
        <AnimatePresence mode="wait">
          <motion.span
            key={`${r?.lang}-${r?.dialect}`}
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 6 }}
            className="rounded-full border border-line bg-ink-900/70 px-2.5 py-1 font-mono text-[11px]"
          >
            {!r ? "waiting for a question" : lang ? `${DIALECT[r.dialect] || r.dialect} ${LANG[lang]} · ${Math.round((r.dialect_conf || 0) * 100)}%` : `${LANG[r.lang] || r.lang} · no regional dialect`}
          </motion.span>
        </AnimatePresence>
      </div>

      <div className="relative overflow-hidden rounded-2xl border border-line bg-ink-950/60">
        <motion.svg
          className="block aspect-[4/3] w-full"
          initial={false}
          animate={{ viewBox: `${view.x} ${view.y} ${view.w} ${view.h}` }}
          transition={{ duration: 1.1, ease: [0.65, 0, 0.35, 1] }}
          role="img"
          aria-label={
            top ? `Map of India highlighting ${DIALECT[top.key]} ${LANG[top.lang]} around ${top.town}` : "Map of India with the regions of the seven supported dialects"
          }
        >
          <defs>
            <radialGradient id="dm-glow">
              <stop offset="0%" stopColor="rgb(var(--sky))" stopOpacity="0.85" />
              <stop offset="45%" stopColor="rgb(var(--dusk))" stopOpacity="0.35" />
              <stop offset="100%" stopColor="rgb(var(--dusk))" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="dm-arc" x1="0" x2="1">
              <stop offset="0" stopColor="rgb(var(--dusk))" />
              <stop offset="1" stopColor="rgb(var(--sun))" />
            </linearGradient>
          </defs>

          <g>
            {india.locations.map((s) => (
              <path
                key={s.id}
                d={s.path}
                className={cn("transition-[fill] duration-700", lit.has(s.id) ? "fill-sky/25" : "fill-ink-800")}
                stroke="var(--line)"
                strokeWidth={0.6}
                vectorEffect="non-scaling-stroke"
              >
                <title>{s.name}</title>
              </path>
            ))}
          </g>

          {/* every supported variety, glowing by its classifier score */}
          {HOMES.map((h) => {
            const p = project(h.lat, h.lon);
            const active = lang === h.lang;
            const score = active ? scores.get(h.key) ?? 0 : 0;
            const isTop = top === h;
            const visible = !lang || active;
            return (
              <g key={`${h.lang}-${h.key}`} style={{ pointerEvents: "none" }}>
                <motion.circle
                  cx={p.x}
                  cy={p.y}
                  fill="url(#dm-glow)"
                  initial={false}
                  animate={{ r: unit * (active ? 3 + score * 16 : 3.5), opacity: visible ? (active ? 0.25 + score * 0.75 : 0.45) : 0.12 }}
                  transition={{ type: "spring", stiffness: 90, damping: 16 }}
                />
                {isTop && (
                  <motion.circle
                    cx={p.x}
                    cy={p.y}
                    fill="none"
                    stroke="rgb(var(--sky))"
                    strokeWidth={0.4 * unit}
                    initial={{ r: unit * 1.5, opacity: 0.9 }}
                    animate={{ r: unit * 12, opacity: 0 }}
                    transition={{ repeat: Infinity, duration: 2, ease: "easeOut" }}
                  />
                )}
                <motion.circle
                  cx={p.x}
                  cy={p.y}
                  initial={false}
                  animate={{ r: unit * (isTop ? 1.4 : 0.9), opacity: visible ? 1 : 0.3 }}
                  className={isTop ? "fill-fg" : "fill-sky"}
                />
                {/* Zoomed out, the four Tamil towns are too close to label one by one: one label stands for all. */}
                {h.key !== "standard" && (lang || h.lang === "hi" || h.key === "madurai") && (
                  <motion.text
                    x={p.x + unit * 2.2}
                    y={p.y + unit * 1.1}
                    initial={false}
                    animate={{ opacity: visible ? (isTop || !lang ? 1 : 0.75) : 0 }}
                    fontSize={unit * (isTop ? 3.6 : 3)}
                    fontWeight={isTop ? 700 : 500}
                    className="fill-fg"
                    style={{ paintOrder: "stroke", stroke: "rgb(var(--ink-950))", strokeWidth: unit * 0.8 }}
                  >
                    {!lang && h.lang === "ta" ? "Tamil ×4" : DIALECT[h.key]}
                    {active && ` ${Math.round(score * 100)}%`}
                  </motion.text>
                )}
              </g>
            );
          })}

          {/* the city the question was about, linked to where the speaker's dialect comes from */}
          <AnimatePresence>
            {city && (
              <motion.g key={`${place?.canonical}-${r?.dialect}`} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                {from && Math.hypot(from.x - city.x, from.y - city.y) > unit * 3 && (
                  <motion.path
                    d={`M ${from.x} ${from.y} Q ${(from.x + city.x) / 2} ${Math.min(from.y, city.y) - unit * 12} ${city.x} ${city.y}`}
                    fill="none"
                    stroke="url(#dm-arc)"
                    strokeWidth={0.5 * unit}
                    strokeLinecap="round"
                    // framer-motion's types reject a plain number for pathLength here; the runtime accepts it.
                    variants={{ hide: { pathLength: 0 } as never, show: { pathLength: 1 } as never }}
                    initial="hide"
                    animate="show"
                    transition={{ duration: 1.2, delay: 0.6, ease: "easeInOut" }}
                  />
                )}
                <motion.g initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: "spring", stiffness: 260, damping: 14, delay: 0.9 }} style={{ originX: `${city.x}px`, originY: `${city.y}px` }}>
                  <circle cx={city.x} cy={city.y} r={unit * 1.6} className="fill-sun" />
                  <circle cx={city.x} cy={city.y} r={unit * 0.6} className="fill-ink-950" />
                </motion.g>
              </motion.g>
            )}
          </AnimatePresence>
        </motion.svg>

        {city && place && (
          <div className="pointer-events-none absolute bottom-2 left-2 flex items-center gap-1.5 rounded-full border border-line bg-ink-900/80 px-2.5 py-1 text-[11px] backdrop-blur">
            <MapPin className="size-3 text-sun" aria-hidden="true" />
            asked about {place.names?.en || place.canonical}
          </div>
        )}
      </div>

      <p className="mt-3 text-[11px] leading-relaxed text-mute">
        Glow = dialect classifier score for the detected language.{" "}
        {r && !lang ? "English has no regional variety here, so the whole map is shown." : "Standard Hindi and Tamil are placed at a central city for display only."} Map:{" "}
        <a className="underline underline-offset-2 hover:text-fg" href="https://github.com/VictorCazanave/svg-maps/tree/master/packages/india" target="_blank" rel="noopener">
          svg-maps/india
        </a>{" "}
        (CC BY 4.0); boundaries illustrative.
      </p>
    </section>
  );
}
