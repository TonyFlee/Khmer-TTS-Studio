"use client";

import { useMemo } from "react";
import { SAMPLE_PHRASES } from "@/lib/samples";
import { countCodePoints, hasKhmer } from "@/lib/format";
import { SparkIcon, XIcon } from "./Icons";

interface TextEditorProps {
  value: string;
  onChange: (value: string) => void;
  maxLength: number;
  disabled?: boolean;
  onGenerate: () => void;
  onUseSample: (text: string) => void;
}

export function TextEditor({
  value,
  onChange,
  maxLength,
  disabled,
  onGenerate,
  onUseSample,
}: TextEditorProps) {
  const count = countCodePoints(value);
  const overLimit = count > maxLength;
  const empty = value.trim().length === 0;
  const khmer = hasKhmer(value);
  const khmerCount = useMemo(
    () => Array.from(value).filter((char) => /[\u1780-\u17ff]/.test(char)).length,
    [value],
  );

  return (
    <section className="card flex min-h-[420px] flex-col p-4 sm:p-5" aria-labelledby="text-heading">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 id="text-heading" className="text-sm font-semibold text-mist-100">
            Khmer text
          </h2>
          <p className="mt-0.5 text-xs text-mist-400">
            Type or paste Khmer Unicode. Ctrl + Enter generates speech.
          </p>
        </div>
        <div
          className={`rounded-full border px-2.5 py-1 font-mono text-[11px] tabular-nums ${
            overLimit
              ? "border-coral-500/60 bg-coral-500/10 text-coral-400"
              : "border-ink-600 bg-ink-800 text-mist-300"
          }`}
          aria-live="polite"
        >
          {count.toLocaleString()} / {maxLength.toLocaleString()}
        </div>
      </div>

      <div className="relative mt-3 flex-1">
        <textarea
          value={value}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={(event) => {
            if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
              event.preventDefault();
              onGenerate();
            }
          }}
          disabled={disabled}
          lang="km"
          spellCheck={false}
          placeholder="សួស្តី! វាយអត្ថបទខ្មែរនៅទីនេះ..."
          aria-label="Khmer text to synthesize"
          aria-describedby="text-help"
          className="khmer-input h-full min-h-[250px] w-full resize-y rounded-lg border border-ink-600 bg-ink-950/60 p-4 text-[19px] leading-[1.9] text-mist-100 placeholder:text-mist-500 focus:border-brass-500 focus:outline-none focus:ring-2 focus:ring-brass-500/20 disabled:cursor-not-allowed disabled:opacity-60 sm:min-h-[280px]"
        />
        {value.length > 0 ? (
          <button
            type="button"
            onClick={() => onChange("")}
            className="absolute right-2.5 top-2.5 inline-flex h-7 w-7 items-center justify-center rounded-md border border-ink-600 bg-ink-850/90 text-mist-400 transition-colors hover:border-coral-500/60 hover:text-coral-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-jade-400"
            aria-label="Clear text"
            title="Clear text"
          >
            <XIcon className="h-3.5 w-3.5" />
          </button>
        ) : null}
      </div>

      <div id="text-help" className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px]">
        <span className={overLimit ? "text-coral-400" : "text-mist-500"}>
          {overLimit
            ? `Remove ${(count - maxLength).toLocaleString()} characters to continue.`
            : `${khmerCount.toLocaleString()} Khmer characters`}
        </span>
        {!empty && !khmer ? (
          <span className="text-coral-400">Khmer script is required.</span>
        ) : null}
        {empty ? <span className="text-mist-500">Enter Khmer text to begin.</span> : null}
      </div>

      <div className="mt-4 border-t border-ink-700 pt-3">
        <div className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wide text-mist-500">
          <SparkIcon className="h-3.5 w-3.5" />
          Test phrases
        </div>
        <div className="mt-2 flex flex-wrap gap-2">
          {SAMPLE_PHRASES.map((sample) => (
            <button
              key={sample.label}
              type="button"
              onClick={() => onUseSample(sample.text)}
              className="group flex max-w-full items-center gap-2 rounded-full border border-ink-600 bg-ink-800/70 px-3 py-1.5 text-left transition-colors hover:border-brass-500/60 hover:bg-ink-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-jade-400"
              title={sample.text}
            >
              <span className="text-[10px] font-medium uppercase tracking-wide text-brass-400">
                {sample.label}
              </span>
              <span className="khmer-label truncate text-[12px] text-mist-300 group-hover:text-mist-100">
                {sample.text}
              </span>
            </button>
          ))}
        </div>
      </div>
    </section>
  );
}
