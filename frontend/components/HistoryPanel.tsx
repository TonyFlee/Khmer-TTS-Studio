"use client";

import { resolveAudioUrl } from "@/lib/api";
import { formatDuration, formatRelativeTime } from "@/lib/format";
import type { GenerationRecord } from "@/lib/types";
import { DownloadIcon, LoaderIcon, PlayIcon, TrashIcon } from "./Icons";

interface HistoryPanelProps {
  items: GenerationRecord[];
  currentId: string | null;
  deletingId: string | null;
  loading: boolean;
  onPlay: (record: GenerationRecord) => void;
  onDelete: (record: GenerationRecord) => void;
}

export function HistoryPanel({
  items,
  currentId,
  deletingId,
  loading,
  onPlay,
  onDelete,
}: HistoryPanelProps) {
  return (
    <section className="card flex flex-col p-4 sm:p-5" aria-labelledby="history-heading">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h2 id="history-heading" className="text-sm font-semibold text-mist-100">
            Recent generations
          </h2>
          <p className="mt-0.5 text-xs text-mist-400">
            Stored on this machine and removed automatically after 48 hours.
          </p>
        </div>
        <span className="rounded-full border border-ink-600 px-2 py-1 font-mono text-[10px] text-mist-500">
          {items.length}
        </span>
      </div>

      <div className="mt-3 flex-1">
        {loading ? (
          <div className="flex items-center justify-center gap-2 py-10 text-xs text-mist-500">
            <LoaderIcon className="h-4 w-4 animate-spin-slow" />
            Loading history…
          </div>
        ) : items.length === 0 ? (
          <div className="flex flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-ink-600 px-4 py-10 text-center">
            <p className="text-xs font-medium text-mist-300">Nothing generated yet</p>
            <p className="max-w-[240px] text-[11px] leading-relaxed text-mist-500">
              Your recent Khmer audio will appear here with quick replay and download.
            </p>
          </div>
        ) : (
          <ul className="space-y-2">
            {items.map((item) => {
              const active = item.id === currentId;
              const beingDeleted = deletingId === item.id;
              return (
                <li
                  key={item.id}
                  className={`group flex items-start gap-2.5 rounded-lg border p-2.5 transition-colors ${
                    active
                      ? "border-brass-500/50 bg-brass-500/5"
                      : "border-ink-700 bg-ink-850/60 hover:border-ink-600"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => onPlay(item)}
                    className={`mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-jade-400 ${
                      active
                        ? "border-brass-500 bg-brass-400 text-ink-950 hover:bg-brass-300"
                        : "border-ink-600 bg-ink-800 text-mist-200 hover:border-brass-500/60 hover:text-brass-300"
                    }`}
                    aria-label={`Play ${item.text_preview}`}
                    title="Load and play"
                  >
                    <PlayIcon className="h-3.5 w-3.5 translate-x-px" />
                  </button>

                  <div className="min-w-0 flex-1">
                    <p className="khmer-label line-clamp-1 text-[12px] leading-relaxed text-mist-200">
                      {item.text_preview}
                    </p>
                    <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[10px] text-mist-500">
                      <span className="uppercase">{item.format}</span>
                      <span>{formatDuration(item.duration_sec)}</span>
                      <span className="capitalize">{item.voice_label}</span>
                      <span>{formatRelativeTime(item.created_at)}</span>
                    </div>
                  </div>

                  <div className="flex shrink-0 items-center gap-0.5">
                    <a
                      href={resolveAudioUrl(item.download_url)}
                      download
                      className="flex h-7 w-7 items-center justify-center rounded-md text-mist-500 transition-colors hover:bg-ink-700 hover:text-brass-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-jade-400"
                      aria-label="Download audio"
                      title="Download"
                    >
                      <DownloadIcon className="h-3.5 w-3.5" />
                    </a>
                    <button
                      type="button"
                      onClick={() => onDelete(item)}
                      disabled={beingDeleted}
                      className="flex h-7 w-7 items-center justify-center rounded-md text-mist-500 transition-colors hover:bg-coral-500/10 hover:text-coral-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-coral-400 disabled:opacity-50"
                      aria-label="Delete audio"
                      title="Delete"
                    >
                      {beingDeleted ? (
                        <LoaderIcon className="h-3.5 w-3.5 animate-spin-slow" />
                      ) : (
                        <TrashIcon className="h-3.5 w-3.5" />
                      )}
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      <p className="mt-3 border-t border-ink-700 pt-2.5 text-[10px] leading-relaxed text-mist-500">
        History is local to this backend. Audio IDs are random and cannot be guessed.
      </p>
    </section>
  );
}
