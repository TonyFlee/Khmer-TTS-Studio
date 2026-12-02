"use client";

import type { ReactNode } from "react";
import type { HealthResponse } from "@/lib/types";
import { CheckIcon, LoaderIcon, ServerIcon, WifiIcon, XIcon } from "./Icons";

type BackendState = "loading" | "online" | "offline";

interface StatusChipProps {
  tone: "ok" | "warn" | "bad" | "muted";
  label: string;
  detail?: string;
  icon?: ReactNode;
  title?: string;
}

const toneClasses: Record<StatusChipProps["tone"], string> = {
  ok: "border-jade-600/60 bg-jade-600/10 text-jade-300",
  warn: "border-brass-600/60 bg-brass-600/10 text-brass-300",
  bad: "border-coral-500/60 bg-coral-500/10 text-coral-400",
  muted: "border-ink-600 bg-ink-800 text-mist-400",
};

function StatusChip({ tone, label, detail, icon, title }: StatusChipProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium leading-none ${toneClasses[tone]}`}
      title={title ?? detail ?? label}
    >
      {icon}
      <span>{label}</span>
    </span>
  );
}

interface StatusBarProps {
  backendState: BackendState;
  health: HealthResponse | null;
  onRetry: () => void;
}

export function StatusBar({ backendState, health, onRetry }: StatusBarProps) {
  const model = health?.model;
  const online = health?.engines.online;
  const localReady = Boolean(model?.available);
  const ffmpeg = Boolean(health?.ffmpeg.available);

  return (
    <div className="flex flex-wrap items-center gap-2">
      <StatusChip
        tone={backendState === "online" ? "ok" : backendState === "loading" ? "muted" : "bad"}
        label={
          backendState === "online"
            ? "Backend online"
            : backendState === "loading"
              ? "Checking backend"
              : "Backend offline"
        }
        icon={
          backendState === "loading" ? (
            <LoaderIcon className="h-3 w-3 animate-spin-slow" />
          ) : backendState === "online" ? (
            <CheckIcon className="h-3 w-3" />
          ) : (
            <XIcon className="h-3 w-3" />
          )
        }
        title={
          backendState === "offline"
            ? "Start the API with scripts\\start-backend.ps1, then click retry."
            : undefined
        }
      />
      <StatusChip
        tone={localReady ? "ok" : "warn"}
        label={localReady ? "Local model ready" : "Model not downloaded"}
        icon={<ServerIcon className="h-3 w-3" />}
        title={model?.note ?? undefined}
      />
      <StatusChip
        tone={health?.offline_ready ? "ok" : "warn"}
        label={health?.offline_ready ? "Offline ready" : "Offline setup incomplete"}
        icon={<CheckIcon className="h-3 w-3" />}
        title={
          health?.offline_ready
            ? "Local generation and FFmpeg are ready. Works without internet after the model download."
            : "The local model or FFmpeg is missing."
        }
      />
      <StatusChip
        tone={online?.available ? "ok" : "muted"}
        label={online?.available ? "Edge online" : "Online unavailable"}
        icon={<WifiIcon className="h-3 w-3" />}
        title={online?.note ?? undefined}
      />
      {!ffmpeg && backendState === "online" ? (
        <StatusChip
          tone="bad"
          label="FFmpeg missing"
          icon={<XIcon className="h-3 w-3" />}
          title="Install FFmpeg or set FFMPEG_PATH in .env."
        />
      ) : null}
      {backendState === "offline" ? (
        <button
          type="button"
          onClick={onRetry}
          className="rounded-full border border-ink-600 px-2.5 py-1 text-[11px] font-medium text-mist-200 transition-colors hover:border-brass-500 hover:text-brass-300"
        >
          Retry
        </button>
      ) : null}
    </div>
  );
}
