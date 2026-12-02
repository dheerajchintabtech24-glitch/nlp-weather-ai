import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "node:path";

// Dev: `npm run dev` on :5173 proxies /api to the Python server (scripts/serve.py, default :7860).
// Build: `npm run build` writes the static site to ../web_v2, which serve.py serves with `--ui v2`.
export default defineConfig({
  plugins: [react()],
  resolve: { alias: { "@": path.resolve(__dirname, "src") } },
  server: {
    port: 5173,
    proxy: { "/api": { target: process.env.API_URL || "http://127.0.0.1:7860", changeOrigin: true } },
  },
  build: { outDir: "../web_v2", emptyOutDir: true },
});
