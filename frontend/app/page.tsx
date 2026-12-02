"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ApiRequestError,
  API_BASE,
  deleteGeneration,
  generateSpeech,
  getHealth,
  getHistory,
  getVoices,
} from "@/lib/api";
import { countCodePoints, hasKhmer } from "@/lib/format";
import { PRESET_DEFAULTS, SAMPLE_PHRASES } from "@/lib/samples";
import type {
  EngineDescriptor,
  GenerationRecord,
  GenerationStatus,
  HealthResponse,
  PresetRecipe,
  VoicesResponse,
} from "@/lib/types";
import { AudioPlayer } from "@/components/AudioPlayer";
import { HistoryPanel } from "@/components/HistoryPanel";
import { AlertIcon, SparkIcon } from "@/components/Icons";
import { StatusBar } from "@/components/StatusBar";
import { TextEditor } from "@/components/TextEditor";
import { VoiceControls } from "@/components/VoiceControls";

type BackendState = "loading" | "online" | "offline";

interface UiError {
  message: string;
  code: string | null;
}

function describeGenerationError(error: unknown): UiError {
  if (error instanceof ApiRequestError) {
    let message = error.message;
    if (error.code === "engine_not_ready" || error.code === "model_not_downloaded") {
      message =
        "The local model is not ready. Run scripts\\download-model.ps1, then retry. " +
        message;
    } else if (error.code === "ffmpeg_missing") {
      message =
        "FFmpeg is missing. Install it with: winget install Gyan.FFmpeg, then restart the backend. " +
        message;
    } else if (error.code.startsWith("online_")) {
      message =
        "The online Edge TTS service failed. Check your internet connection, or switch to the Local engine. " +
        message;
    } else if (error.code === "rate_limited") {
      message = "The generation rate limit was reached. Wait a minute and try again.";
    }
    return { message, code: error.code };
  }
  if (error instanceof Error) return { message: error.message, code: "unexpected_error" };
  return { message: "An unexpected error occurred.", code: "unexpected_error" };
}

const FALLBACK_PRESETS: Record<string, PresetRecipe> = Object.fromEntries(
  Object.entries(PRESET_DEFAULTS).map(([id, recipe]) => [
    id,
    {
      label: recipe.fallbackLabel,
      speed: recipe.speed,
      pitch: recipe.pitch,
      volume: recipe.volume,
      description: "",
    },
  ]),
);

export default function HomePage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [voices, setVoices] = useState<VoicesResponse | null>(null);
  const [backendState, setBackendState] = useState<BackendState>("loading");
  const [backendIssue, setBackendIssue] = useState<string | null>(null);

  const [text, setText] = useState(SAMPLE_PHRASES[0].text);
  const [engineId, setEngineId] = useState("local");
  const [voiceId, setVoiceId] = useState("");
  const [preset, setPreset] = useState("natural");
  const [speed, setSpeed] = useState(1);
  const [pitch, setPitch] = useState(1);
  const [volume, setVolume] = useState(1);
  const [intensity, setIntensity] = useState(0.7);
  const [format, setFormat] = useState<"wav" | "mp3">("wav");

  const [current, setCurrent] = useState<GenerationRecord | null>(null);
  const [autoPlay, setAutoPlay] = useState(false);
  const [history, setHistory] = useState<GenerationRecord[]>([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const [status, setStatus] = useState<GenerationStatus>("idle");
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState<UiError | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const generatingRef = useRef(false);

  const refreshHistory = useCallback(async () => {
    try {
      const response = await getHistory(12);
      setHistory(response.items);
    } catch {
      // History is secondary; the health banner explains backend outages.
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  const refreshMeta = useCallback(async (showLoading = true) => {
    if (showLoading) setBackendState("loading");
    try {
      const [nextHealth, nextVoices] = await Promise.all([getHealth(), getVoices()]);
      setHealth(nextHealth);
      setVoices(nextVoices);
      setBackendState("online");
      setBackendIssue(null);
      setEngineId((previous) => {
        const previousEngine = nextVoices.engines.find((item) => item.id === previous);
        if (previousEngine?.available) return previous;
        const preferred =
          nextVoices.engines.find(
            (item) => item.id === nextVoices.default_engine && item.available,
          ) ??
          nextVoices.engines.find((item) => item.available) ??
          nextVoices.engines[0];
        return preferred?.id ?? previous;
      });
    } catch (issue) {
      setBackendState("offline");
      setBackendIssue(
        issue instanceof ApiRequestError
          ? issue.message
          : "Could not reach the backend.",
      );
    }
  }, []);

  const pollHealth = useCallback(async () => {
    try {
      const nextHealth = await getHealth();
      setHealth(nextHealth);
      setBackendState("online");
      setBackendIssue(null);
    } catch {
      setBackendState("offline");
    }
  }, []);

  useEffect(() => {
    void refreshMeta();
    void refreshHistory();
    const interval = setInterval(() => {
      void pollHealth();
    }, 20_000);
    return () => clearInterval(interval);
  }, [pollHealth, refreshHistory, refreshMeta]);

  useEffect(() => {
    const engine = voices?.engines.find((item) => item.id === engineId);
    if (!engine) return;
    setVoiceId((previous) => {
      if (engine.voices.some((voice) => voice.id === previous)) return previous;
      return engine.voices[0]?.id ?? "";
    });
  }, [engineId, voices]);

  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, []);

  const engines = voices?.engines ?? [];
  const selectedEngine: EngineDescriptor | null =
    engines.find((item) => item.id === engineId) ?? null;
  const maxLength = health?.limits.max_text_length ?? 1000;
  const characterCount = countCodePoints(text);
  const khmerPresent = hasKhmer(text);
  const ffmpegAvailable = Boolean(health?.ffmpeg.available);
  const presetMap = voices?.presets ?? FALLBACK_PRESETS;

  const disabledReason = useMemo(() => {
    if (backendState === "loading") return "Connecting to the backend…";
    if (backendState === "offline") return "The backend is offline. Start it and retry.";
    if (!selectedEngine) return "Loading available engines…";
    if (!selectedEngine.available) {
      return selectedEngine.status.note ?? "This engine is not available.";
    }
    if (!ffmpegAvailable) return "Install FFmpeg, then restart the backend.";
    if (!text.trim()) return "Enter Khmer text.";
    if (!khmerPresent) return "The text must contain Khmer script.";
    if (characterCount > maxLength) return "The text is over the character limit.";
    if (!voiceId) return "Select a voice.";
    return null;
  }, [
    backendState,
    characterCount,
    ffmpegAvailable,
    khmerPresent,
    maxLength,
    selectedEngine,
    text,
    voiceId,
  ]);

  const canGenerate = disabledReason === null && status !== "generating";

  const applyPreset = useCallback(
    (id: string) => {
      const recipe = presetMap[id];
      if (!recipe) return;
      setPreset(id);
      setSpeed(recipe.speed);
      setPitch(recipe.pitch);
      setVolume(recipe.volume);
      if (id === "meme") {
        setIntensity(0.7);
      } else if (id === "robot") {
        setIntensity(0.5);
      }
    },
    [presetMap],
  );

  const handleParamChange = useCallback(
    (setter: (value: number) => void) => (value: number) => {
      setter(value);
      setPreset("custom");
    },
    [],
  );

  const handleGenerate = useCallback(async () => {
    if (!canGenerate || !selectedEngine || !voiceId || generatingRef.current) return;
    generatingRef.current = true;
    setStatus("generating");
    setError(null);
    setElapsed(0);
    const startedAt = performance.now();
    if (timerRef.current) clearInterval(timerRef.current);
    timerRef.current = setInterval(() => {
      setElapsed((performance.now() - startedAt) / 1000);
    }, 120);

    try {
      const record = await generateSpeech({
        text,
        engine: selectedEngine.id,
        voice: voiceId,
        preset,
        speed,
        pitch,
        volume,
        intensity: preset === "meme" || preset === "robot" ? intensity : undefined,
        format,
      });
      setCurrent(record);
      setAutoPlay(true);
      setStatus("success");
      setHistory((previous) => [
        record,
        ...previous.filter((item) => item.id !== record.id),
      ].slice(0, 12));
      void refreshHistory();
    } catch (generationError) {
      setStatus("error");
      setError(describeGenerationError(generationError));
    } finally {
      generatingRef.current = false;
      if (timerRef.current) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
    }
  }, [
    canGenerate,
    selectedEngine,
    voiceId,
    text,
    preset,
    speed,
    pitch,
    volume,
    format,
    refreshHistory,
  ]);

  const handlePlayHistory = useCallback((record: GenerationRecord) => {
    setCurrent({ ...record });
    setAutoPlay(true);
  }, []);

  const handleDelete = useCallback(
    async (record: GenerationRecord) => {
      const confirmed = window.confirm(
        "Delete this generated audio? This removes it from the local history.",
      );
      if (!confirmed) return;
      setDeletingId(record.id);
      try {
        await deleteGeneration(record.id);
        setHistory((previous) => previous.filter((item) => item.id !== record.id));
        if (current?.id === record.id) setCurrent(null);
      } catch (deleteError) {
        const described = describeGenerationError(deleteError);
        if (described.code === "audio_not_found") {
          setHistory((previous) => previous.filter((item) => item.id !== record.id));
          if (current?.id === record.id) setCurrent(null);
        } else {
          setError(described);
        }
      } finally {
        setDeletingId(null);
      }
    },
    [current?.id],
  );

  const setupNotice = useMemo(() => {
    if (backendState === "offline") {
      return {
        tone: "bad" as const,
        title: "Backend is not reachable",
        body:
          backendIssue ??
          `Could not reach ${API_BASE}. Start the API with scripts\\start-backend.ps1.`,
        code: "scripts\\start-backend.ps1",
      };
    }
    if (backendState === "online" && health && !health.ffmpeg.available) {
      return {
        tone: "warn" as const,
        title: "FFmpeg is missing",
        body:
          "FFmpeg applies speed, pitch, volume, the robot preset, and MP3 export. Install it and restart the backend.",
        code: "winget install Gyan.FFmpeg",
      };
    }
    if (backendState === "online" && health && !health.model?.available) {
      return {
        tone: "warn" as const,
        title: "Local model not downloaded",
        body:
          "The online engine can still work, but offline generation needs the local Khmer model.",
        code: "scripts\\download-model.ps1",
      };
    }
    return null;
  }, [backendIssue, backendState, health]);

  const headerDocs = `${API_BASE}/docs`;

  return (
    <div className="min-h-screen bg-ink-950 text-mist-100">
      <main className="mx-auto max-w-[1400px] px-4 py-5 sm:px-6 lg:px-8 lg:py-7">
        <header className="flex flex-col gap-4 border-b border-ink-700 pb-5 xl:flex-row xl:items-center xl:justify-between">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-brass-500/40 bg-brass-500/10 font-khmer text-2xl text-brass-300">
              ខ
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-baseline gap-x-2.5 gap-y-1">
                <h1 className="text-xl font-semibold tracking-tight text-mist-100 sm:text-2xl">
                  Khmer TTS Studio
                </h1>
                <span className="rounded-full border border-ink-600 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wide text-mist-500">
                  Free · local-first
                </span>
              </div>
              <p className="mt-1 text-xs text-mist-400 sm:text-[13px]">
                Natural Khmer speech, playful effects, and offline generation. No paid API keys.
              </p>
            </div>
          </div>
          <div className="flex flex-col items-start gap-2 xl:items-end">
            <StatusBar
              backendState={backendState}
              health={health}
              onRetry={() => {
                void refreshMeta();
                void refreshHistory();
              }}
            />
            <div className="flex items-center gap-3 text-[10px] text-mist-500">
              <a
                href={headerDocs}
                target="_blank"
                rel="noreferrer"
                className="underline decoration-ink-600 underline-offset-2 transition-colors hover:text-brass-300"
              >
                API docs
              </a>
              <span className="hidden sm:inline">Swagger UI</span>
              <span className="hidden font-mono sm:inline">{API_BASE}</span>
            </div>
          </div>
        </header>

        {setupNotice ? (
          <div
            className={`mt-4 flex flex-col gap-2 rounded-lg border p-3 text-xs sm:flex-row sm:items-center sm:justify-between ${
              setupNotice.tone === "bad"
                ? "border-coral-500/50 bg-coral-500/10 text-coral-400"
                : "border-brass-600/50 bg-brass-600/10 text-brass-300"
            }`}
            role="status"
          >
            <div className="flex items-start gap-2">
              <AlertIcon className="mt-0.5 h-4 w-4 shrink-0" />
              <div>
                <p className="font-medium text-mist-100">{setupNotice.title}</p>
                <p className="mt-0.5 leading-relaxed">{setupNotice.body}</p>
              </div>
            </div>
            <code className="shrink-0 self-start rounded border border-white/10 bg-ink-950/40 px-2 py-1 font-mono text-[10px] sm:self-auto">
              {setupNotice.code}
            </code>
          </div>
        ) : null}

        <div className="mt-5 grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1.18fr)_minmax(340px,0.82fr)] lg:gap-5">
          <TextEditor
            value={text}
            onChange={setText}
            maxLength={maxLength}
            onGenerate={() => {
              void handleGenerate();
            }}
            onUseSample={(sample) => {
              setText(sample);
              setError(null);
            }}
          />
          <VoiceControls
            engines={engines}
            engineId={engineId}
            onEngineChange={(id) => {
              setEngineId(id);
              setError(null);
            }}
            voiceId={voiceId}
            onVoiceChange={setVoiceId}
            presets={presetMap}
            preset={preset}
            onPresetSelect={applyPreset}
            speed={speed}
            pitch={pitch}
            volume={volume}
            intensity={intensity}
            onSpeedChange={handleParamChange(setSpeed)}
            onPitchChange={handleParamChange(setPitch)}
            onVolumeChange={handleParamChange(setVolume)}
            onIntensityChange={(value) => {
              setIntensity(value);
              setPreset("custom");
            }}
            format={format}
            onFormatChange={setFormat}
            canGenerate={canGenerate}
            disabledReason={disabledReason}
            generating={status === "generating"}
            elapsedSec={elapsed}
            onGenerate={() => {
              void handleGenerate();
            }}
            ffmpegAvailable={ffmpegAvailable}
            errorMessage={error?.message ?? null}
            errorCode={error?.code ?? null}
            onDismissError={() => setError(null)}
          />
        </div>

        <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1.18fr)_minmax(340px,0.82fr)] lg:gap-5">
          <AudioPlayer record={current} autoPlay={autoPlay} />
          <HistoryPanel
            items={history}
            currentId={current?.id ?? null}
            deletingId={deletingId}
            loading={historyLoading}
            onPlay={handlePlayHistory}
            onDelete={(record) => {
              void handleDelete(record);
            }}
          />
        </div>

        <footer className="mt-6 flex flex-col gap-2 border-t border-ink-700 pt-4 text-[10px] leading-relaxed text-mist-500 sm:flex-row sm:items-center sm:justify-between">
          <p>
            Local model{" "}
            <a
              href="https://huggingface.co/sengtha/khmer-tts-female-v2"
              target="_blank"
              rel="noreferrer"
              className="underline decoration-ink-600 underline-offset-2 hover:text-brass-300"
            >
              sengtha/khmer-tts-female-v2
            </a>{" "}
            · CC-BY-SA-4.0 · trained on DDD-Cambodia. Online voice is optional Edge TTS.
          </p>
          <p className="flex items-center gap-1.5">
            <SparkIcon className="h-3 w-3 text-brass-500" />
            Generated audio is stored locally and cleaned up automatically.
          </p>
        </footer>
      </main>
    </div>
  );
}
