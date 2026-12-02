import { useCallback, useEffect, useRef, useState } from "react";
import { api, type DemoStep } from "@/lib/api";
import { sleep } from "@/lib/utils";
import type { Assistant } from "./useAssistant";

export type DemoStatus = "idle" | "loading" | "running" | "paused" | "done";

/**
 * Guided demo: plays the scripted turns from /api/demo (scripts/serve.py DEMO) through the real assistant,
 * one after another, waiting for each spoken reply before moving on.
 */
export function useDemo(a: Assistant) {
  const [steps, setSteps] = useState<DemoStep[]>([]);
  const [index, setIndex] = useState(-1);
  const [status, setStatus] = useState<DemoStatus>("idle");
  const [phase, setPhase] = useState<"asking" | "reading">("asking");

  const aRef = useRef(a);
  aRef.current = a;
  const run = useRef(0);
  const paused = useRef(false);
  const skip = useRef<() => void>(() => {});

  // A promise the Next button (or Exit) resolves early.
  const skippable = (p: Promise<unknown>) =>
    Promise.race([p, new Promise<void>((r) => (skip.current = r))]);

  const untilIdle = async (id: number) => {
    for (let i = 0; i < 200 && run.current === id && aRef.current.busy; i++) await sleep(50);
  };
  const whilePaused = async (id: number) => {
    while (paused.current && run.current === id) await sleep(120);
  };

  const start = useCallback(async () => {
    const id = ++run.current;
    paused.current = false;
    setStatus("loading");
    setIndex(-1);
    let list: DemoStep[] = [];
    try {
      list = (await api.demo()).steps || [];
    } catch {
      list = [];
    }
    if (run.current !== id) return;
    if (!list.length) {
      setStatus("idle");
      return;
    }
    setSteps(list);
    await aRef.current.reset();
    document.getElementById("console")?.scrollIntoView({ behavior: "smooth", block: "start" });
    setStatus("running");
    await sleep(700);

    for (let i = 0; i < list.length; i++) {
      await whilePaused(id);
      if (run.current !== id) return;
      setIndex(i);
      setPhase("asking");
      await untilIdle(id);
      if (run.current !== id) return;
      await aRef.current.ask(list[i].text, { replyLang: list[i].reply_lang || "auto" });
      if (run.current !== id) return;
      setPhase("reading");
      // Let the voice finish (capped), then a moment to read the note.
      await skippable(Promise.race([aRef.current.waitForSpeech(), sleep(15000)]));
      if (run.current !== id) return;
      await skippable(sleep(2600));
      await whilePaused(id);
    }
    if (run.current === id) setStatus("done");
  }, []);

  const exit = useCallback(() => {
    run.current += 1;
    paused.current = false;
    skip.current();
    aRef.current.stop();
    setStatus("idle");
    setIndex(-1);
  }, []);

  const next = useCallback(() => {
    aRef.current.stopSpeaking();
    skip.current();
  }, []);

  const togglePause = useCallback(() => {
    paused.current = !paused.current;
    if (paused.current) aRef.current.stopSpeaking();
    setStatus(paused.current ? "paused" : "running");
  }, []);

  const close = useCallback(() => {
    setStatus("idle");
    setIndex(-1);
  }, []);

  useEffect(() => () => void (run.current += 1), []);

  // `active`: the caption panel is open; `playing`: a tour is in progress (the start button turns into Stop).
  return { steps, index, status, phase, start, exit, next, togglePause, close, active: status !== "idle", playing: status !== "idle" && status !== "done" };
}

export type Demo = ReturnType<typeof useDemo>;
