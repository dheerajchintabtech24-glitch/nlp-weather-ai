// Types and calls for the Python server in scripts/serve.py.

export type Slots = {
  place?: { canonical?: string | null; surface?: string; names?: Record<string, string> } | null;
  date?: Record<string, unknown> | null;
  timeofday?: string | null;
  descriptor?: string | null;
};

export type Day = { date: string; offset: number; weekday: number; code: number; tmax: number; tmin: number; pop: number; precip?: number; wind?: number };

/** Phone-style display data from WeatherTool._view (city-local times, values straight from Open-Meteo). */
export type PhoneView = {
  timezone?: string;
  now?: string;
  is_day?: boolean | null;
  current_temp?: number | null;
  current_code?: number | null;
  feels_like?: number | null;
  humidity?: number | null;
  focus_date: string;
  focus_offset: number;
  highlight: number[];
  hours: { time: string; temp: number; pop: number; code: number; is_day: boolean }[];
  outlook: { date: string; offset: number; weekday: number; code: number; tmax: number; tmin: number; pop: number }[];
  sunrise?: string | null;
  sunset?: string | null;
  uv?: number | null;
};

export type WeatherView = {
  kind?: string;
  place?: { canonical?: string; names?: Record<string, string>; lat?: number; lon?: number };
  descriptor?: string;
  condition?: string | null;
  code?: number | null;
  temp?: number | null;
  tmax?: number | null;
  tmin?: number | null;
  pop?: number | null;
  humidity?: number | null;
  wind?: number | null;
  days: Day[];
  view?: PhoneView | null;
  travel?: { km?: number; eta_min?: number; base_min?: number; factor?: number; reason?: string; origin?: string };
};

export type SpeechPlace =
  | { status: "corrected"; heard: string; canonical: string }
  | { status: "clarify"; heard: string; options: { canonical: string; names: Record<string, string> }[] }
  | null;

export type AskResult = {
  cancelled?: boolean;
  text: string;
  lang: string;
  script_shares?: Record<string, number>;
  dialect: string;
  dialect_conf: number;
  dialect_source?: string;
  dialect_scores: { dialect: string; score: number }[];
  nlu: { intent: string; intent_conf: number; slots?: { type: string; value: string }[]; tags?: string[] };
  tokens?: string[];
  mode: string;
  state: { intent?: string | null; slots: Slots };
  provenance: Record<string, "new" | "carried" | "empty">;
  weather: WeatherView | null;
  trace: { title: string; detail: string }[];
  reply_lang: string;
  response: string;
  response_standard: string;
  reply_dialect: string;
  reply_rewrites: { from: string; to: string }[];
  speech_lang: string;
  speech_text: string;
  speech_dialect: string;
  speech_place: SpeechPlace;
};

export type Health = {
  ok: boolean;
  nlu?: string;
  nlu_requested?: string;
  nlu_fallback?: string | null;
  offline?: boolean;
  asr?: boolean;
  asr_model?: string;
  dialect_id?: boolean;
  dialects?: Record<string, string[]>;
};

export type Metrics = {
  active?: string;
  dialect_id?: { svm?: { macro_f1?: number; accuracy?: number } };
  weather?: Record<string, { intent_acc?: number; slot_f1?: number; canon_f1?: number; frame_acc?: number }>;
  context?: Record<string, { jga?: number; intent_acc?: number }>;
};

async function post<T>(url: string, body: unknown, signal?: AbortSignal): Promise<T> {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body ?? {}),
    signal,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error((data as { error?: string }).error || `request failed (${res.status})`);
  return data as T;
}

export type DemoStep = { text: string; reply_lang: string | null; title: string; note: string };

export const api = {
  demo: () => fetch("/api/demo").then((r) => r.json() as Promise<{ steps: DemoStep[] }>),
  health: () => fetch("/api/health").then((r) => r.json() as Promise<Health>),
  metrics: () => fetch("/api/metrics").then((r) => r.json() as Promise<Metrics>),
  ask: (
    body: { text: string; reply_lang: string; here?: { lat: number; lon: number } | null; speech?: boolean; place_choice?: string },
    signal?: AbortSignal,
  ) => post<AskResult>("/api/ask", body, signal),
  restyle: (text: string, lang: string, dialect: string) =>
    post<{ response: string; reply_dialect: string; reply_rewrites: { from: string; to: string }[]; speech_text: string; speech_lang: string; speech_dialect: string }>(
      "/api/restyle",
      { text, lang, dialect },
    ),
  speak: (text: string, lang: string) => post<{ speech_audio: string; speech_audio_mime?: string }>("/api/speak", { text, lang }),
  transcribe: (wav_b64: string, lang: string, signal?: AbortSignal) =>
    post<{ text: string; lang: string }>("/api/transcribe", { wav_b64, lang }, signal),
  reset: () => post<{ ok: boolean }>("/api/reset", {}),
  cancel: (text: string) => post<{ ok: boolean }>("/api/cancel", { text }),
};
