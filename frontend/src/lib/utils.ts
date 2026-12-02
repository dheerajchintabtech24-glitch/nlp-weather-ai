import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const LANG: Record<string, string> = { en: "English", hi: "Hindi", ta: "Tamil" };
export const NATIVE: Record<string, string> = { en: "English", hi: "हिंदी", ta: "தமிழ்" };
export const DIALECT: Record<string, string> = {
  standard: "Standard",
  bhojpuri: "Bhojpuri",
  haryanvi: "Haryanvi",
  bambaiya: "Bambaiya",
  chennai: "Chennai",
  kongu: "Kongu",
  madurai: "Madurai",
  nellai: "Nellai",
};

export const LANG_TINT: Record<string, string> = {
  en: "text-sky border-sky/30 bg-sky/10",
  hi: "text-sun border-sun/30 bg-sun/10",
  ta: "text-dusk border-dusk/30 bg-dusk/10",
};

type DateSlot = { current?: boolean; weekend?: boolean; range?: [number, number]; offset?: number; weekday?: number } | null | undefined;
type PlaceSlot = { canonical?: string | null; surface?: string } | null | undefined;

export function prettyDate(d: DateSlot) {
  if (!d) return "—";
  if (d.current) return "now";
  if (d.weekend) return "weekend";
  if (d.range) return `+${d.range[0]}…+${d.range[1]} days`;
  if (d.offset !== undefined) {
    const map: Record<string, string> = { "-1": "yesterday", "0": "today", "1": "tomorrow", "2": "day after" };
    return map[String(d.offset)] || `+${d.offset} days`;
  }
  if (d.weekday !== undefined) return ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][d.weekday];
  return "—";
}

export function prettyPlace(p: PlaceSlot) {
  if (!p) return "—";
  if (p.canonical === "@home") return "home";
  if (p.canonical === "@context") return "this city";
  return p.canonical || p.surface || "—";
}

export const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
