"use client";

import type { EngineDescriptor, PresetRecipe } from "@/lib/types";
import { PRESET_DEFAULTS, PRESET_ORDER } from "@/lib/samples";
import {
  AlertIcon,
  CheckIcon,
  LoaderIcon,
  SparkIcon,
  WifiIcon,
  XIcon,
} from "./Icons";

interface VoiceControlsProps {
  engines: EngineDescriptor[];
  engineId: string;
  onEngineChange: (id: string) => void;
  voiceId: string;
  onVoiceChange: (id: string) => void;
  presets: Record<string, PresetRecipe>;
  preset: string;
  onPresetSelect: (id: string) => void;
  speed: number;
  pitch: number;
  volume: number;
  intensity: number;
  onSpeedChange: (value: number) => void;
  onPitchChange: (value: number) => void;
  onVolumeChange: (value: number) => void;
  onIntensityChange: (value: number) => void;
  format: "wav" | "mp3";
  onFormatChange: (format: "wav" | "mp3") => void;
  canGenerate: boolean;
  disabledReason: string | null;
  generating: boolean;
  elapsedSec: number;
  onGenerate: () => void;
  ffmpegAvailable: boolean;
  errorMessage: string | null;
  errorCode: string | null;
  onDismissError: () => void;
}

function SliderRow({
  id,
  label,
  value,
  min,
  max,
  step,
  display,
  onChange,
}: {
  id: string;
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  display: string;
  onChange: (value: number) => void;
}) {
  return (
    <div>
      <div className="flex items-baseline justify-between gap-3">
        <label htmlFor={id} className="text-xs font-medium text-mist-200">
          {label}
        </label>
        <output htmlFor={id} className="font-mono text-[11px] tabular-nums text-brass-300">
          {display}
        </output>
      </div>
      <input
        id={id}
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(event) => onChange(Number(event.target.value))}
        className="range-brass mt-2 w-full"
      />
    </div>
  );
}

function EngineOption({
  engine,
  selected,
  onSelect,
}: {
  engine: EngineDescriptor;
  selected: boolean;
  onSelect: () => void;
}) {
  const isOnline = engine.mode === "online";
  return (
    <button
      type="button"
      onClick={onSelect}
      disabled={!engine.available}
      aria-pressed={selected}
      title={engine.status.note ?? undefined}
      className={`relative flex flex-col items-start gap-1 rounded-lg border p-3 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-jade-400 disabled:cursor-not-allowed disabled:opacity-55 ${
        selected
          ? "border-brass-500 bg-brass-500/10"
          : "border-ink-600 bg-ink-850 hover:border-ink-500"
      }`}
    >
      <span className="flex w-full items-center justify-between gap-2">
        <span className="flex items-center gap-1.5 text-xs font-semibold text-mist-100">
          {isOnline ? <WifiIcon className="h-3.5 w-3.5" /> : <SparkIcon className="h-3.5 w-3.5" />}
          {isOnline ? "Online" : "Local"}
        </span>
        <span
          className={`h-1.5 w-1.5 rounded-full ${engine.available ? "bg-jade-400" : "bg-coral-500"}`}
          aria-hidden="true"
        />
      </span>
      <span className="text-[11px] leading-snug text-mist-400">
        {isOnline ? "Edge TTS · needs internet" : "Offline ONNX · private"}
      </span>
      <span className="mt-0.5 text-[10px] uppercase tracking-wide text-mist-500">
        {engine.available ? engine.label : "Unavailable"}
      </span>
    </button>
  );
}

export function VoiceControls({
  engines,
  engineId,
  onEngineChange,
  voiceId,
  onVoiceChange,
  presets,
  preset,
  onPresetSelect,
  speed,
  pitch,
  volume,
  intensity,
  onSpeedChange,
  onPitchChange,
  onVolumeChange,
  onIntensityChange,
  format,
  onFormatChange,
  canGenerate,
  disabledReason,
  generating,
  elapsedSec,
  onGenerate,
  ffmpegAvailable,
  errorMessage,
  errorCode,
  onDismissError,
}: VoiceControlsProps) {
  const engine = engines.find((item) => item.id === engineId) ?? null;
  const voices = engine?.voices ?? [];
  const status = engine?.status;

  return (
    <section className="card flex flex-col p-4 sm:p-5" aria-labelledby="controls-heading">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h2 id="controls-heading" className="text-sm font-semibold text-mist-100">
            Voice &amp; effects
          </h2>
          <p className="mt-0.5 text-xs text-mist-400">
            Choose an engine, voice, and delivery.
          </p>
        </div>
        <span className="rounded-full border border-ink-600 px-2 py-1 text-[10px] font-medium uppercase tracking-wide text-mist-400">
          {format.toUpperCase()}
        </span>
      </div>

      {errorMessage ? (
        <div
          role="alert"
          className="mt-3 rounded-lg border border-coral-500/50 bg-coral-500/10 p-3 text-xs text-coral-400"
        >
          <div className="flex items-start gap-2">
            <AlertIcon className="mt-0.5 h-4 w-4 shrink-0" />
            <div className="min-w-0 flex-1">
              <p className="font-medium text-mist-100">Generation failed</p>
              <p className="mt-1 leading-relaxed">{errorMessage}</p>
              {errorCode ? (
                <p className="mt-1 font-mono text-[10px] text-coral-400/80">{errorCode}</p>
              ) : null}
            </div>
            <button
              type="button"
              onClick={onDismissError}
              className="rounded p-1 text-coral-400 hover:bg-coral-500/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-coral-400"
              aria-label="Dismiss error"
            >
              <XIcon className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      ) : null}

      <div className="mt-4">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-medium uppercase tracking-wide text-mist-500">
            Engine
          </span>
          <span className="text-[10px] text-mist-500">Local is offline after download</span>
        </div>
        <div className="mt-2 grid grid-cols-2 gap-2">
          {engines.map((item) => (
            <EngineOption
              key={item.id}
              engine={item}
              selected={item.id === engineId}
              onSelect={() => onEngineChange(item.id)}
            />
          ))}
        </div>
        {engine && !engine.available ? (
          <p className="mt-2 text-[11px] leading-relaxed text-brass-300">
            {status?.note ?? "This engine is unavailable."}
          </p>
        ) : null}
      </div>

      <div className="mt-4">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-medium uppercase tracking-wide text-mist-500">
            Voice
          </span>
          <span className="text-[10px] text-mist-500">Gender depends on engine</span>
        </div>
        <div className="mt-2 grid gap-2" role="radiogroup" aria-label="Voice">
          {voices.length ? (
            voices.map((voice) => {
              const active = voice.id === voiceId;
              return (
                <button
                  key={voice.id}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  onClick={() => onVoiceChange(voice.id)}
                  className={`flex items-center justify-between gap-3 rounded-lg border px-3 py-2.5 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-jade-400 ${
                    active
                      ? "border-jade-500/70 bg-jade-500/10"
                      : "border-ink-600 bg-ink-850 hover:border-ink-500"
                  }`}
                >
                  <span className="min-w-0">
                    <span className="block truncate text-xs font-medium text-mist-100">
                      {voice.label}
                    </span>
                    <span className="mt-0.5 block text-[10px] capitalize text-mist-500">
                      {voice.gender} · {(voice.sample_rate / 1000).toFixed(2)} kHz
                    </span>
                  </span>
                  {active ? <CheckIcon className="h-4 w-4 shrink-0 text-jade-400" /> : null}
                </button>
              );
            })
          ) : (
            <p className="rounded-lg border border-ink-600 bg-ink-850 px-3 py-2 text-[11px] text-mist-500">
              No voices available for this engine.
            </p>
          )}
        </div>
      </div>

      <div className="mt-4">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-medium uppercase tracking-wide text-mist-500">
            Preset
          </span>
          {preset === "custom" ? (
            <span className="text-[10px] font-medium text-brass-300">Custom</span>
          ) : null}
        </div>
        <div className="mt-2 grid grid-cols-3 gap-1.5">
          {PRESET_ORDER.map((id) => {
            const recipe: PresetRecipe =
              presets[id] ?? {
                label: PRESET_DEFAULTS[id].fallbackLabel,
                speed: PRESET_DEFAULTS[id].speed,
                pitch: PRESET_DEFAULTS[id].pitch,
                volume: PRESET_DEFAULTS[id].volume,
                description: "",
              };
            const active = preset === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => onPresetSelect(id)}
                aria-pressed={active}
                title={recipe.description}
                className={`rounded-md border px-2 py-1.5 text-[11px] font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-jade-400 ${
                  active
                    ? "border-brass-500 bg-brass-500/15 text-brass-300"
                    : "border-ink-600 bg-ink-850 text-mist-300 hover:border-ink-500 hover:text-mist-100"
                }`}
              >
                {recipe.label}
              </button>
            );
          })}
        </div>
        {preset === "robot" ? (
          <p className="mt-1.5 text-[10px] text-mist-500">
            Robot adds bit-crush and tremolo texture. Adjusting a slider switches to Custom.
          </p>
        ) : null}
        {preset === "meme" ? (
          <p className="mt-1.5 text-[10px] text-mist-500">
            Meme Voice adds a bouncy cartoon texture. Adjust sliders or intensity to tweak it.
          </p>
        ) : null}
      </div>

      <div className="mt-4 space-y-3.5">
        <SliderRow
          id="speed"
          label="Speed"
          value={speed}
          min={0.5}
          max={2}
          step={0.05}
          display={`${speed.toFixed(2)}×`}
          onChange={onSpeedChange}
        />
        <SliderRow
          id="pitch"
          label="Pitch"
          value={pitch}
          min={0.5}
          max={2}
          step={0.05}
          display={`${Math.round((pitch - 1) * 100) >= 0 ? "+" : ""}${Math.round((pitch - 1) * 100)}%`}
          onChange={onPitchChange}
        />
        <SliderRow
          id="volume"
          label="Volume"
          value={volume}
          min={0}
          max={2}
          step={0.05}
          display={`${Math.round(volume * 100)}%`}
          onChange={onVolumeChange}
        />
        {preset === "meme" || preset === "robot" ? (
          <SliderRow
            id="intensity"
            label="Effect intensity"
            value={intensity}
            min={0}
            max={1}
            step={0.05}
            display={`${Math.round(intensity * 100)}%`}
            onChange={onIntensityChange}
          />
        ) : null}
      </div>

      <div className="mt-4">
        <span className="text-[11px] font-medium uppercase tracking-wide text-mist-500">
          Export
        </span>
        <div className="mt-2 grid grid-cols-2 gap-1.5 rounded-lg border border-ink-600 bg-ink-950/50 p-1">
          {(["wav", "mp3"] as const).map((item) => (
            <button
              key={item}
              type="button"
              onClick={() => onFormatChange(item)}
              aria-pressed={format === item}
              className={`rounded-md px-2 py-1.5 text-[11px] font-semibold uppercase tracking-wide transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-jade-400 ${
                format === item
                  ? "bg-ink-700 text-brass-300"
                  : "text-mist-400 hover:text-mist-200"
              }`}
            >
              {item}
            </button>
          ))}
        </div>
        {!ffmpegAvailable ? (
          <p className="mt-1.5 text-[10px] text-coral-400">
            FFmpeg is required for effects and export.
          </p>
        ) : null}
      </div>

      <div className="mt-auto pt-4">
        <button
          type="button"
          onClick={onGenerate}
          disabled={!canGenerate}
          className="group relative flex w-full items-center justify-center gap-2 overflow-hidden rounded-lg bg-brass-400 px-4 py-3 text-sm font-semibold text-ink-950 transition-colors hover:bg-brass-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass-300 focus-visible:ring-offset-2 focus-visible:ring-offset-ink-900 disabled:cursor-not-allowed disabled:bg-ink-700 disabled:text-mist-500"
        >
          {generating ? (
            <>
              <LoaderIcon className="h-4 w-4 animate-spin-slow" />
              Generating · {elapsedSec.toFixed(1)}s
            </>
          ) : (
            <>
              <SparkIcon className="h-4 w-4" />
              Generate speech
            </>
          )}
        </button>
        {generating ? (
          <div
            className="mt-2 h-1 overflow-hidden rounded-full bg-ink-700"
            role="progressbar"
            aria-label="Generating speech"
          >
            <div className="h-full w-1/3 animate-indeterminate rounded-full bg-brass-400" />
          </div>
        ) : null}
        {!generating && disabledReason ? (
          <p className="mt-2 text-center text-[10px] leading-relaxed text-mist-500">{disabledReason}</p>
        ) : null}
        {generating ? (
          <p className="mt-2 text-center text-[10px] text-mist-500">
            The first local request loads the model. Long text takes longer.
          </p>
        ) : null}
      </div>

      <div className="mt-3 border-t border-ink-700 pt-3">
        <p className="text-[10px] leading-relaxed text-mist-500">
          Pitch, speed, and funny presets are audio effects. They do not create a
          genuinely different speaker or clone a voice.
        </p>
        {status ? (
          <p className="mt-1.5 truncate font-mono text-[10px] text-mist-500" title={status.note ?? ""}>
            {engine?.mode === "local"
              ? [
                  status.downloaded ? "model downloaded" : "model missing",
                  status.loaded ? "loaded" : "loads on first use",
                  status.provider ?? (status.loaded ? undefined : "CPU"),
                  status.sample_rate ? `${(status.sample_rate / 1000).toFixed(2)} kHz` : null,
                ]
                  .filter(Boolean)
                  .join(" · ")
              : "third-party service · internet required"}
          </p>
        ) : null}
      </div>
    </section>
  );
}
