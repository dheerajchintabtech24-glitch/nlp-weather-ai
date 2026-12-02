const v = (name) => `rgb(var(--${name}) / <alpha-value>)`;

/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      // Every colour is a CSS variable (RGB channels) set per theme in index.css, so `bg-ink-900/60` etc. still work.
      colors: {
        ink: { 950: v("ink-950"), 900: v("ink-900"), 850: v("ink-850"), 800: v("ink-800"), 700: v("ink-700") },
        line: "var(--line)",
        fg: v("fg"),
        mute: v("mute"),
        tint: v("tint"),
        sky: { DEFAULT: v("sky") },
        aqua: v("aqua"),
        sun: v("sun"),
        dusk: v("dusk"),
        rose: { DEFAULT: v("rose") },
      },
      fontFamily: {
        sans: ["Inter", "Noto Sans Devanagari", "Noto Sans Tamil", "system-ui", "sans-serif"],
        display: ["'Space Grotesk'", "Inter", "Noto Sans Devanagari", "Noto Sans Tamil", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"],
      },
      keyframes: {
        "aur-a": { "0%,100%": { transform: "translate(0,0) scale(1)" }, "50%": { transform: "translate(8%,10%) scale(1.15)" } },
        "aur-b": { "0%,100%": { transform: "translate(0,0) scale(1.1)" }, "50%": { transform: "translate(-10%,6%) scale(.9)" } },
        "aur-c": { "0%,100%": { transform: "translate(0,0)" }, "50%": { transform: "translate(6%,-10%) scale(1.2)" } },
        shine: { "0%,60%": { transform: "translateX(0)" }, "100%": { transform: "translateX(420%)" } },
        marquee: { from: { transform: "translateX(0)" }, to: { transform: "translateX(-50%)" } },
        rain: { from: { transform: "translateY(-10vh)" }, to: { transform: "translateY(110vh)" } },
      },
      animation: {
        "aur-a": "aur-a 18s ease-in-out infinite",
        "aur-b": "aur-b 22s ease-in-out infinite",
        "aur-c": "aur-c 26s ease-in-out infinite",
        shine: "shine 4.5s ease-in-out infinite",
        marquee: "marquee 40s linear infinite",
      },
    },
  },
  plugins: [],
};
