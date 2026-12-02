// Microphone capture as 16 kHz mono WAV for Whisper (same format as the original web/app.js).

export function floatToWav(float32: Float32Array, sampleRate: number) {
  const n = float32.length;
  const buf = new ArrayBuffer(44 + n * 2);
  const view = new DataView(buf);
  const str = (off: number, s: string) => {
    for (let i = 0; i < s.length; i++) view.setUint8(off + i, s.charCodeAt(i));
  };
  str(0, "RIFF");
  view.setUint32(4, 36 + n * 2, true);
  str(8, "WAVE");
  str(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  str(36, "data");
  view.setUint32(40, n * 2, true);
  let off = 44;
  for (let i = 0; i < n; i++, off += 2) {
    const s = Math.max(-1, Math.min(1, float32[i]));
    view.setInt16(off, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return new Blob([buf], { type: "audio/wav" });
}

export function downsample(input: Float32Array, inRate: number, outRate: number) {
  if (Math.abs(inRate - outRate) < 1) return input;
  const ratio = inRate / outRate;
  const n = Math.round(input.length / ratio);
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const x = i * ratio;
    const i0 = Math.floor(x);
    const i1 = Math.min(i0 + 1, input.length - 1);
    const f = x - i0;
    out[i] = input[i0] * (1 - f) + input[i1] * f;
  }
  return out;
}

export async function blobToB64(blob: Blob) {
  const bytes = new Uint8Array(await blob.arrayBuffer());
  let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s);
}

export type Recording = {
  stop: () => Promise<{ wav: Blob; seconds: number } | null>;
  level: () => number;
};

/** Starts recording; `level()` gives a 0..1 loudness for the visualiser. */
export async function startRecording(): Promise<Recording> {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  const ctx = new AudioContext();
  const src = ctx.createMediaStreamSource(stream);
  const proc = ctx.createScriptProcessor(4096, 1, 1);
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 256;
  const chunks: Float32Array[] = [];
  proc.onaudioprocess = (e) => chunks.push(new Float32Array(e.inputBuffer.getChannelData(0)));
  const gain = ctx.createGain();
  gain.gain.value = 0;
  src.connect(analyser);
  src.connect(proc);
  proc.connect(gain);
  gain.connect(ctx.destination);
  const data = new Uint8Array(analyser.frequencyBinCount);
  const started = performance.now();

  return {
    level() {
      analyser.getByteTimeDomainData(data);
      let peak = 0;
      for (const v of data) peak = Math.max(peak, Math.abs(v - 128));
      return Math.min(1, peak / 64);
    },
    async stop() {
      try {
        proc.disconnect();
      } catch {
        /* already disconnected */
      }
      stream.getTracks().forEach((t) => t.stop());
      const rate = ctx.sampleRate;
      await ctx.close();
      const len = chunks.reduce((a, c) => a + c.length, 0);
      const held = (performance.now() - started) / 1000;
      if (held < 0.35 || len < rate * 0.35) return null;
      const samples = new Float32Array(len);
      let o = 0;
      for (const c of chunks) {
        samples.set(c, o);
        o += c.length;
      }
      return { wav: floatToWav(downsample(samples, rate, 16000), 16000), seconds: held };
    },
  };
}
