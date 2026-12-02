"use client";

import { useEffect, useRef, useState } from "react";
import { resolveAudioUrl } from "@/lib/api";
import { formatBytes, formatDuration, formatRelativeTime } from "@/lib/format";
import type { GenerationRecord } from "@/lib/types";
import {
  DownloadIcon,
  PauseIcon,
  PlayIcon,
  ReplayIcon,
  WaveIcon,
} from "./Icons";

interface AudioPlayerProps {
  record: GenerationRecord | null;
  autoPlay?: boolean;
}

const BAR_HEIGHTS = [24, 42, 30, 56, 36, 66, 44, 72, 52, 38, 60, 28, 46, 34];

export function AudioPlayer({ record, autoPlay = false }: AudioPlayerProps) {
  const audioRef = useRef<HTMLAudioElement>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [audioError, setAudioError] = useState<string | null>(null);

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;
    setCurrentTime(0);
    setIsPlaying(false);
    setDuration(record?.duration_sec ?? 0);
    setAudioError(null);
    audio.load();
    if (record && autoPlay) {
      const playPromise = audio.play();
      if (playPromise) {
        playPromise.catch(() => {
          // Browser autoplay policies can block this; the play button still works.
          setIsPlaying(false);
        });
      }
    }
  }, [record?.id, record, autoPlay]);

  if (!record) {
    return (
      <section className="card flex min-h-[260px] flex-col p-4 sm:p-5" aria-labelledby="output-heading">
        <h2 id="output-heading" className="text-sm font-semibold text-mist-100">
          Output
        </h2>
        <div className="flex flex-1 flex-col items-center justify-center gap-4 py-10 text-center">
          <div className="flex items-end gap-1 text-ink-600" aria-hidden="true">
            {BAR_HEIGHTS.map((height, index) => (
              <span
                key={index}
                className="w-1.5 rounded-full bg-ink-700"
                style={{ height: `${Math.max(10, height * 0.55)}px` }}
              />
            ))}
          </div>
          <div>
            <p className="text-sm font-medium text-mist-300">No audio yet</p>
            <p className="mt-1 max-w-xs text-xs leading-relaxed text-mist-500">
              Generate Khmer speech, then play, replay, and download it here.
            </p>
          </div>
        </div>
      </section>
    );
  }

  const displayDuration = Number.isFinite(duration) && duration > 0 ? duration : record.duration_sec;
  const progress = displayDuration > 0 ? Math.min(100, (currentTime / displayDuration) * 100) : 0;

  const togglePlayback = async () => {
    const audio = audioRef.current;
    if (!audio) return;
    if (audio.paused) {
      if (audio.ended) {
        audio.currentTime = 0;
      }
      try {
        await audio.play();
      } catch {
        setAudioError("The browser could not play this audio. Try downloading it.");
      }
    } else {
      audio.pause();
    }
  };

  const replay = async () => {
    const audio = audioRef.current;
    if (!audio) return;
    audio.currentTime = 0;
    try {
      await audio.play();
    } catch {
      setAudioError("The browser could not play this audio. Try downloading it.");
    }
  };

  return (
    <section className="card flex flex-col p-4 sm:p-5" aria-labelledby="output-heading">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 id="output-heading" className="text-sm font-semibold text-mist-100">
            Output
          </h2>
          <p className="mt-0.5 text-xs text-mist-400">
            {record.engine_label} · {record.voice_label}
          </p>
        </div>
        <div className="flex items-center gap-1.5">
          <a
            href={resolveAudioUrl(record.download_url)}
            download
            className="inline-flex h-8 items-center gap-1.5 rounded-md border border-ink-600 bg-ink-850 px-2.5 text-[11px] font-medium text-mist-200 transition-colors hover:border-brass-500/60 hover:text-brass-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-jade-400"
          >
            <DownloadIcon className="h-3.5 w-3.5" />
            Download {record.format.toUpperCase()}
          </a>
        </div>
      </div>

      <div className="mt-4 rounded-xl border border-ink-700 bg-ink-950/50 p-3.5">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={togglePlayback}
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-brass-400 text-ink-950 transition-colors hover:bg-brass-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass-300 focus-visible:ring-offset-2 focus-visible:ring-offset-ink-900"
            aria-label={isPlaying ? "Pause audio" : "Play audio"}
          >
            {isPlaying ? <PauseIcon className="h-5 w-5" /> : <PlayIcon className="h-5 w-5 translate-x-0.5" />}
          </button>

          <div className="min-w-0 flex-1">
            <div className="relative">
              <input
                type="range"
                min={0}
                max={Math.max(displayDuration, 0.1)}
                step={0.05}
                value={Math.min(currentTime, displayDuration || 0.1)}
                onChange={(event) => {
                  const audio = audioRef.current;
                  if (!audio) return;
                  const next = Number(event.target.value);
                  audio.currentTime = next;
                  setCurrentTime(next);
                }}
                aria-label="Audio position"
                className="range-brass w-full"
              />
              <div
                className="pointer-events-none absolute left-0 top-1/2 h-0.5 -translate-y-1/2 rounded-full bg-brass-500/60"
                style={{ width: `${progress}%` }}
                aria-hidden="true"
              />
            </div>
            <div className="mt-1 flex items-center justify-between font-mono text-[10px] tabular-nums text-mist-500">
              <span>{formatDuration(currentTime)}</span>
              <span>{formatDuration(displayDuration)}</span>
            </div>
          </div>

          <button
            type="button"
            onClick={replay}
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-ink-600 text-mist-400 transition-colors hover:border-ink-500 hover:text-mist-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-jade-400"
            aria-label="Replay from start"
            title="Replay"
          >
            <ReplayIcon className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-1.5">
          <span className="rounded border border-ink-600 bg-ink-850 px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wide text-mist-300">
            {record.format}
          </span>
          <span className="rounded border border-ink-600 bg-ink-850 px-1.5 py-0.5 text-[10px] text-mist-400">
            {record.sample_rate.toLocaleString()} Hz
          </span>
          <span className="rounded border border-ink-600 bg-ink-850 px-1.5 py-0.5 text-[10px] text-mist-400">
            {formatBytes(record.size_bytes)}
          </span>
          <span className="rounded border border-ink-600 bg-ink-850 px-1.5 py-0.5 text-[10px] capitalize text-mist-400">
            {record.preset}
          </span>
          <span className="ml-auto text-[10px] text-mist-500">{formatRelativeTime(record.created_at)}</span>
        </div>

        <audio
          ref={audioRef}
          src={resolveAudioUrl(record.audio_url)}
          preload="metadata"
          onLoadedMetadata={(event) => {
            const value = event.currentTarget.duration;
            if (Number.isFinite(value)) setDuration(value);
          }}
          onTimeUpdate={(event) => setCurrentTime(event.currentTarget.currentTime)}
          onPlay={() => setIsPlaying(true)}
          onPause={() => setIsPlaying(false)}
          onEnded={() => {
            setIsPlaying(false);
            setCurrentTime(displayDuration);
          }}
          onError={() => setAudioError("Audio could not be loaded. It may have expired; generate again.")}
        />
      </div>

      {audioError ? (
        <p className="mt-2 text-[11px] text-coral-400" role="alert">
          {audioError}
        </p>
      ) : null}

      <div className="mt-3 rounded-lg border border-ink-700 bg-ink-850/60 p-3">
        <div className="flex items-center gap-1.5 text-[10px] font-medium uppercase tracking-wide text-mist-500">
          <WaveIcon className="h-3.5 w-3.5" />
          Preview text
        </div>
        <p className="khmer-label mt-1 line-clamp-2 text-[13px] leading-relaxed text-mist-300">
          {record.text_preview}
        </p>
      </div>

      {record.warnings.length ? (
        <ul className="mt-2 space-y-1">
          {record.warnings.slice(0, 3).map((warning) => (
            <li key={warning} className="text-[10px] leading-relaxed text-brass-300/90">
              · {warning}
            </li>
          ))}
        </ul>
      ) : null}
    </section>
  );
}
