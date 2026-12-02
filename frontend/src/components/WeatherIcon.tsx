import { Cloud, CloudMoon, Moon, CloudDrizzle, CloudFog, CloudLightning, CloudRain, CloudSnow, CloudSun, Sun, type LucideIcon } from "lucide-react";

export const CONDITION: Record<string, { icon: LucideIcon; label: string; tint: string; glow: string }> = {
  clear: { icon: Sun, label: "Clear", tint: "text-sun", glow: "rgba(251,191,36,0.35)" },
  partly_cloudy: { icon: CloudSun, label: "Partly cloudy", tint: "text-sun", glow: "rgba(251,191,36,0.25)" },
  cloudy: { icon: Cloud, label: "Cloudy", tint: "text-mute", glow: "rgba(148,163,209,0.25)" },
  fog: { icon: CloudFog, label: "Fog", tint: "text-mute", glow: "rgba(148,163,209,0.25)" },
  drizzle: { icon: CloudDrizzle, label: "Drizzle", tint: "text-sky", glow: "rgba(56,189,248,0.3)" },
  rain: { icon: CloudRain, label: "Rain", tint: "text-sky", glow: "rgba(56,189,248,0.35)" },
  showers: { icon: CloudRain, label: "Showers", tint: "text-sky", glow: "rgba(56,189,248,0.35)" },
  snow: { icon: CloudSnow, label: "Snow", tint: "text-fg", glow: "rgba(232,237,248,0.3)" },
  thunderstorm: { icon: CloudLightning, label: "Thunderstorm", tint: "text-dusk", glow: "rgba(167,139,250,0.35)" },
};

const GROUPS: [number[], string][] = [
  [[0], "clear"],
  [[1, 2], "partly_cloudy"],
  [[3], "cloudy"],
  [[45, 48], "fog"],
  [[51, 53, 55, 56, 57], "drizzle"],
  [[61, 63, 65, 66, 67], "rain"],
  [[71, 73, 75, 77, 85, 86], "snow"],
  [[80, 81, 82], "showers"],
  [[95, 96, 99], "thunderstorm"],
];

export function groupOf(code?: number | null) {
  if (code == null) return "cloudy";
  return GROUPS.find(([codes]) => codes.includes(code))?.[1] ?? "cloudy";
}

export function WeatherIcon({ condition, className, isDay = true, plain }: { condition?: string | null; className?: string; isDay?: boolean; plain?: boolean }) {
  const c = CONDITION[condition || "cloudy"] || CONDITION.cloudy;
  // At night a clear or partly cloudy sky shows the moon, as phone weather apps do.
  const Icon = !isDay && condition === "clear" ? Moon : !isDay && condition === "partly_cloudy" ? CloudMoon : c.icon;
  return <Icon aria-hidden="true" className={`${plain ? "" : c.tint} ${className ?? ""}`} strokeWidth={1.6} />;
}
