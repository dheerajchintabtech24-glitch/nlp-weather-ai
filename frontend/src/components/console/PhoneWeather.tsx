import { AnimatePresence, animate, motion, useMotionValue, useTransform } from "framer-motion";
import { Droplets, Gauge, Navigation, Sun, Sunrise, Sunset, Thermometer, Wind } from "lucide-react";
import { useEffect, useMemo, useRef, type ReactNode } from "react";
import { CONDITION, WeatherIcon, groupOf } from "@/components/WeatherIcon";
import type { AskResult, PhoneView } from "@/lib/api";
import { cn } from "@/lib/utils";

/*
 * Phone-style weather card: local date and time, big temperature, a 24-hour strip, a 10-day outlook and
 * detail tiles. Every number comes from the server's Open-Meteo payload (weather_nlp/tools/weather.py, _view).
 */

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// Open-Meteo times are city-local ISO strings ("2026-12-02T18:30"); read them as-is, no browser time zone.
const parts = (iso: string) => ({ y: +iso.slice(0, 4), mo: +iso.slice(5, 7), d: +iso.slice(8, 10), h: +iso.slice(11, 13), mi: +iso.slice(14, 16) });
const weekday = (iso: string) => (new Date(Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10))).getUTCDay() + 6) % 7;
const hour12 = (h: number) => `${h % 12 || 12} ${h < 12 ? "am" : "pm"}`;
const clockTime = (iso?: string | null) => {
  if (!iso) return "–";
  const p = parts(iso);
  return `${p.h % 12 || 12}:${String(p.mi).padStart(2, "0")} ${p.h < 12 ? "am" : "pm"}`;
};
const dateLabel = (iso: string) => `${DAYS[weekday(iso)]} ${parts(iso).d} ${MONTHS[parts(iso).mo - 1]}`;
const uvLabel = (uv: number) => (uv < 3 ? "Low" : uv < 6 ? "Moderate" : uv < 8 ? "High" : uv < 11 ? "Very high" : "Extreme");

type Sky = { bg: string; rain?: boolean; stars?: boolean; flash?: boolean; sun?: boolean };
function skyFor(cond: string, isDay: boolean): Sky {
  if (cond === "thunderstorm") return { bg: "from-[#1e1240] via-[#241a4a] to-[#3b2f6e]", rain: true, flash: true };
  if (cond === "rain" || cond === "showers" || cond === "drizzle")
    return isDay ? { bg: "from-[#2b3f57] via-[#3a5a7a] to-[#5b7ea0]", rain: true } : { bg: "from-[#0b1424] via-[#14233a] to-[#21364f]", rain: true };
  if (cond === "fog") return { bg: isDay ? "from-[#56606e] via-[#7a8592] to-[#a3adb8]" : "from-[#1b2129] via-[#2b333d] to-[#3d4652]" };
  if (cond === "snow") return { bg: "from-[#4d6a86] via-[#7392b0] to-[#a9c3da]" };
  if (cond === "cloudy") return { bg: isDay ? "from-[#45607d] via-[#5f7d9b] to-[#88a3bd]" : "from-[#121a28] via-[#1d2839] to-[#2c3a50]", stars: !isDay };
  return isDay ? { bg: "from-[#1f6fb8] via-[#3b8fd6] to-[#7cb9ea]", sun: true } : { bg: "from-[#070b1f] via-[#121a3d] to-[#26305e]", stars: true };
}

function Counter({ value }: { value: number }) {
  const mv = useMotionValue(value);
  const text = useTransform(mv, (v) => `${Math.round(v)}°`);
  useEffect(() => {
    const c = animate(mv, value, { duration: 0.9, ease: [0.22, 1, 0.36, 1] });
    return () => c.stop();
  }, [mv, value]);
  return <motion.span>{text}</motion.span>;
}

export function PhoneWeather({ r }: { r: AskResult | null }) {
  const w = r?.weather;
  const v = w?.view;
  if (!w || !v) return <EmptyCard />;

  const names = w.place?.names || {};
  const live = v.focus_offset === 0 && !v.highlight.length && w.kind === "current";
  const isDay = live ? v.is_day !== false : true;
  const cond = (live ? groupOf(v.current_code) : w.condition) || groupOf(w.code);
  const temp = live ? v.current_temp ?? w.temp : w.temp ?? w.tmax;
  const sky = skyFor(cond, isDay);
  const focusRow = v.outlook.find((d) => d.offset === v.focus_offset);
  const sceneKey = `${w.place?.canonical}-${v.focus_date}-${v.highlight.join()}-${cond}-${isDay}`;

  return (
    <section className="relative overflow-hidden rounded-3xl text-white shadow-[0_20px_60px_-25px_rgba(0,0,0,0.7)]" aria-label={`Weather in ${names.en || w.place?.canonical}`}>
      <AnimatePresence initial={false}>
        <motion.div key={sky.bg} className={cn("absolute inset-0 bg-gradient-to-b", sky.bg)} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.9 }} />
      </AnimatePresence>
      <SkyFx sky={sky} />

      <div className="relative p-5 sm:p-6">
        {/* header: city, local time, big temperature */}
        <AnimatePresence mode="wait">
          <motion.div key={sceneKey} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }} transition={{ duration: 0.4 }} className="text-center">
            <p className="font-display text-2xl font-semibold drop-shadow-sm">{names.en || w.place?.canonical}</p>
            <p className="mt-0.5 text-[13px] text-white/80">{[names.hi, names.ta].filter((x) => x && x !== names.en).join(" · ")}</p>
            <p className="mt-1 text-[12px] font-medium text-white/75">{v.now ? `${dateLabel(v.now)} · ${clockTime(v.now)} local time` : ""}</p>
            {!live && (
              <p className="mx-auto mt-2 w-fit rounded-full bg-white/15 px-3 py-1 text-[11.5px] font-semibold backdrop-blur">
                Forecast for {v.focus_offset === 0 ? "today" : v.focus_offset === 1 ? "tomorrow" : dateLabel(v.focus_date)}
                {r?.state?.slots?.timeofday ? ` · ${r.state.slots.timeofday}` : ""}
              </p>
            )}
            <div className="mt-2 flex items-center justify-center gap-3">
              <motion.div animate={{ y: [0, -5, 0] }} transition={{ repeat: Infinity, duration: 4, ease: "easeInOut" }}>
                <WeatherIcon condition={cond} isDay={isDay} plain className="size-14 drop-shadow" />
              </motion.div>
              <p className="font-display text-[5.25rem] font-light leading-none tracking-tighter drop-shadow-sm">{temp != null ? <Counter value={temp} /> : "–°"}</p>
            </div>
            <p className="mt-1 text-base font-medium">{CONDITION[cond]?.label}</p>
            <p className="text-sm text-white/85">
              H:{focusRow?.tmax ?? w.tmax ?? "–"}° L:{focusRow?.tmin ?? w.tmin ?? "–"}°{live && v.feels_like != null ? ` · Feels like ${v.feels_like}°` : ""}
            </p>
          </motion.div>
        </AnimatePresence>

        <Hourly v={v} live={live} />
        <Outlook v={v} live={live} />

        <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
          <Tile icon={<Thermometer className="size-3.5" />} label="Feels like" value={live && v.feels_like != null ? `${v.feels_like}°` : "–"} note={live ? "now" : "only for now"} />
          <Tile icon={<Droplets className="size-3.5" />} label="Humidity" value={live && v.humidity != null ? `${v.humidity}%` : "–"} note={live ? "now" : "only for now"} />
          <Tile icon={<Wind className="size-3.5" />} label="Wind" value={w.wind != null ? `${w.wind} km/h` : "–"} note={live ? "now" : "max that day"} />
          <Tile icon={<Sun className="size-3.5" />} label="UV index" value={v.uv != null ? String(Math.round(v.uv)) : "–"} note={v.uv != null ? `${uvLabel(v.uv)} · max` : ""} />
          <Tile icon={<Sunrise className="size-3.5" />} label="Sunrise" value={clockTime(v.sunrise)} />
          <Tile icon={<Sunset className="size-3.5" />} label="Sunset" value={clockTime(v.sunset)} />
        </div>

        {w.travel && (
          <div className="mt-3 flex items-center gap-3 rounded-2xl bg-black/20 px-4 py-3 text-sm backdrop-blur">
            <Navigation className="size-4 shrink-0" aria-hidden="true" />
            <span>
              {w.travel.origin || "start"} → {names.en || "there"} · {w.travel.km} km · <b>{clock(w.travel.eta_min)}</b>
              <span className="text-white/75"> ({clock(w.travel.base_min)} if clear)</span>
            </span>
          </div>
        )}

        <p className="mt-4 text-center text-[10.5px] text-white/70">
          Weather data by{" "}
          <a className="underline underline-offset-2 hover:text-white" href="https://open-meteo.com/" target="_blank" rel="noopener">
            Open-Meteo.com
          </a>{" "}
          (
          <a className="underline underline-offset-2 hover:text-white" href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">
            CC BY 4.0
          </a>
          ) · routes by OSRM, map data © OpenStreetMap contributors
        </p>
      </div>
    </section>
  );
}

const clock = (mins?: number) => {
  const h = Math.floor((mins || 0) / 60);
  const m = (mins || 0) % 60;
  return h && m ? `${h}h ${m}m` : h ? `${h}h` : `${m}m`;
};

function Glass({ title, icon, children }: { title: string; icon: ReactNode; children: ReactNode }) {
  return (
    <div className="mt-4 rounded-2xl bg-black/20 p-3.5 backdrop-blur-md">
      <p className="mb-2.5 flex items-center gap-1.5 border-b border-white/15 pb-2 text-[11px] font-semibold uppercase tracking-wider text-white/70">
        {icon}
        {title}
      </p>
      {children}
    </div>
  );
}

function Hourly({ v, live }: { v: PhoneView; live: boolean }) {
  const temps = v.hours.map((h) => h.temp);
  const lo = Math.min(...temps);
  const hi = Math.max(...temps);
  const strip = useRef<HTMLDivElement>(null);

  // Bring the asked-about hours into view: the highlighted part of the day, else 6 am on a future day.
  useEffect(() => {
    const el = strip.current;
    if (!el) return;
    const target = el.querySelector<HTMLElement>("[data-marked]") ?? (live ? null : el.querySelector<HTMLElement>('[data-hour="6"]'));
    el.scrollTo({ left: target ? target.offsetLeft - el.offsetLeft - 8 : 0, behavior: "smooth" });
  }, [v.focus_date, v.highlight.join(), live]);

  return (
    <Glass title={live ? "Next 24 hours" : `Hourly · ${dateLabel(v.focus_date)}`} icon={<Gauge className="size-3.5" />}>
      <div ref={strip} className="scrollbar-thin relative -mx-1 flex gap-1 overflow-x-auto px-1 pb-1">
        {v.hours.map((h, i) => {
          const p = parts(h.time);
          const marked = v.highlight.includes(p.h) && h.time.startsWith(v.focus_date);
          // small vertical offset so the row of temperatures reads like a curve
          const lift = hi > lo ? ((h.temp - lo) / (hi - lo)) * 8 : 4;
          return (
            <motion.div
              key={h.time}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: Math.min(i, 12) * 0.025 }}
              data-hour={p.h}
              data-marked={marked && !v.highlight.includes(p.h - 1) ? "" : undefined}
              className={cn("flex min-w-[52px] flex-col items-center gap-1.5 rounded-xl px-1 py-2", marked && "bg-white/20 ring-1 ring-white/40")}
            >
              <span className="text-[11.5px] font-medium text-white/90">{live && i === 0 ? "Now" : p.h === 0 ? DAYS[weekday(h.time)] : hour12(p.h)}</span>
              <WeatherIcon condition={groupOf(h.code)} isDay={h.is_day} plain className="size-5" />
              <span className="h-3 text-[10px] font-semibold text-sky-200">{h.pop >= 10 ? `${h.pop}%` : ""}</span>
              <span className="text-sm font-semibold" style={{ transform: `translateY(${-lift}px)` }}>
                {h.temp}°
              </span>
            </motion.div>
          );
        })}
      </div>
    </Glass>
  );
}

function Outlook({ v, live }: { v: PhoneView; live: boolean }) {
  const { lo, hi } = useMemo(() => ({ lo: Math.min(...v.outlook.map((d) => d.tmin)), hi: Math.max(...v.outlook.map((d) => d.tmax)) }), [v.outlook]);
  const span = Math.max(1, hi - lo);
  return (
    <Glass title={`${v.outlook.length}-day forecast`} icon={<CalendarIcon />}>
      <ul className="divide-y divide-white/10">
        {v.outlook.map((d, i) => {
          const focus = d.offset === v.focus_offset;
          const left = ((d.tmin - lo) / span) * 100;
          const width = Math.max(4, ((d.tmax - d.tmin) / span) * 100);
          const nowDot = live && d.offset === 0 && v.current_temp != null ? ((v.current_temp - lo) / span) * 100 : null;
          return (
            <motion.li
              key={d.date}
              initial={{ opacity: 0, x: -8 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.04 }}
              className={cn("grid grid-cols-[64px_28px_34px_28px_1fr_28px] items-center gap-2 py-2 text-sm", focus && "-mx-2 rounded-xl bg-white/15 px-2")}
            >
              <span className="font-medium">{d.offset === 0 ? "Today" : d.offset === 1 ? "Tmrw" : DAYS[d.weekday]}</span>
              <WeatherIcon condition={groupOf(d.code)} plain className="size-5" />
              <span className="text-[11px] font-semibold text-sky-200">{d.pop >= 20 ? `${d.pop}%` : ""}</span>
              <span className="text-right text-white/70">{d.tmin}°</span>
              <span className="relative h-1.5 rounded-full bg-black/25">
                <motion.span
                  className="absolute inset-y-0 rounded-full bg-gradient-to-r from-sky-300 via-amber-200 to-orange-400"
                  style={{ left: `${left}%`, width: `${width}%` }}
                  initial={{ scaleX: 0, originX: 0 }}
                  animate={{ scaleX: 1 }}
                  transition={{ duration: 0.7, delay: 0.15 + i * 0.04 }}
                />
                {nowDot != null && <span className="absolute top-1/2 size-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white bg-black/40" style={{ left: `${Math.min(100, Math.max(0, nowDot))}%` }} />}
              </span>
              <span className="font-medium">{d.tmax}°</span>
            </motion.li>
          );
        })}
      </ul>
    </Glass>
  );
}

function CalendarIcon() {
  return (
    <svg viewBox="0 0 24 24" className="size-3.5" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
      <rect x="3" y="5" width="18" height="16" rx="2" />
      <path d="M3 10h18M8 3v4M16 3v4" />
    </svg>
  );
}

function Tile({ icon, label, value, note }: { icon: ReactNode; label: string; value: string; note?: string }) {
  return (
    <div className="rounded-2xl bg-black/20 p-3 backdrop-blur-md">
      <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-white/70">
        {icon}
        {label}
      </p>
      <p className="mt-1.5 text-xl font-semibold">{value}</p>
      {note && <p className="text-[11px] text-white/65">{note}</p>}
    </div>
  );
}

/** Rain streaks, stars, sun glow or lightning flashes behind the card. */
function SkyFx({ sky }: { sky: Sky }) {
  const drops = useMemo(() => Array.from({ length: 26 }, (_, i) => ({ left: (i * 37) % 100, delay: (i * 0.23) % 1.6, dur: 0.8 + ((i * 13) % 7) / 10 })), []);
  const stars = useMemo(() => Array.from({ length: 30 }, (_, i) => ({ left: (i * 53) % 100, top: (i * 29) % 45, size: 1 + (i % 3), delay: (i * 0.37) % 3 })), []);
  return (
    <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden motion-reduce:hidden">
      {sky.sun && (
        <motion.div className="absolute -right-10 -top-10 size-48 rounded-full bg-amber-200/50 blur-3xl" animate={{ scale: [1, 1.12, 1], opacity: [0.7, 1, 0.7] }} transition={{ repeat: Infinity, duration: 6 }} />
      )}
      {sky.stars &&
        stars.map((s, i) => (
          <motion.span
            key={i}
            className="absolute rounded-full bg-white"
            style={{ left: `${s.left}%`, top: `${s.top}%`, width: s.size, height: s.size }}
            animate={{ opacity: [0.2, 1, 0.2] }}
            transition={{ repeat: Infinity, duration: 3, delay: s.delay }}
          />
        ))}
      {sky.rain &&
        drops.map((d, i) => (
          <motion.span
            key={i}
            className="absolute top-0 h-8 w-px bg-gradient-to-b from-transparent to-white/50"
            style={{ left: `${d.left}%` }}
            initial={{ y: "-10%" }}
            animate={{ y: ["-10%", "2200%"] }}
            transition={{ repeat: Infinity, duration: d.dur, delay: d.delay, ease: "linear" }}
          />
        ))}
      {sky.flash && <motion.div className="absolute inset-0 bg-white" animate={{ opacity: [0, 0, 0.35, 0, 0.2, 0, 0] }} transition={{ repeat: Infinity, duration: 7, times: [0, 0.6, 0.62, 0.65, 0.67, 0.7, 1] }} />}
    </div>
  );
}

function EmptyCard() {
  return (
    <section className="relative overflow-hidden rounded-3xl bg-gradient-to-b from-[#1f6fb8] via-[#3b8fd6] to-[#7cb9ea] p-6 text-center text-white">
      <SkyFx sky={{ bg: "", sun: true }} />
      <div className="relative py-6">
        <WeatherIcon condition="partly_cloudy" plain className="mx-auto size-14" />
        <p className="mt-3 font-display text-2xl font-semibold">No city yet</p>
        <p className="mx-auto mt-1 max-w-xs text-sm text-white/85">Ask about any city to see its local time, the next 24 hours and a 10-day forecast, like on your phone.</p>
      </div>
    </section>
  );
}
