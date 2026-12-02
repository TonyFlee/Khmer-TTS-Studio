export interface Voice {
  id: string;
  label: string;
  gender: "male" | "female" | "neutral" | string;
  description: string;
  sample_rate: number;
}

export interface EngineStatus {
  id: string;
  enabled: boolean;
  available: boolean;
  downloaded?: boolean;
  loaded?: boolean;
  loading?: boolean;
  installed?: boolean;
  model_id?: string;
  revision?: string;
  license?: string;
  sample_rate?: number;
  size_bytes?: number;
  provider?: string | null;
  load_error?: string | null;
  note?: string | null;
}

export interface EngineSupports {
  speed: boolean;
  pitch: boolean;
  volume: boolean;
  presets: string[];
  note: string;
}

export interface EngineDescriptor {
  id: string;
  label: string;
  mode: "local" | "online" | string;
  available: boolean;
  status: EngineStatus;
  voices: Voice[];
  supports: EngineSupports;
}

export interface PresetRecipe {
  label: string;
  speed: number;
  pitch: number;
  volume: number;
  description: string;
}

export interface VoicesResponse {
  engines: EngineDescriptor[];
  presets: Record<string, PresetRecipe>;
  default_engine: string;
  notes: string[];
  attribution: {
    local_model: string;
    local_model_license: string;
    local_model_source: string;
    training_corpus: string;
  };
}

export interface HealthResponse {
  status: "ok" | "degraded" | string;
  version: string;
  environment: string;
  uptime_seconds: number;
  offline_ready: boolean;
  ffmpeg: { available: boolean; path: string | null };
  engines: {
    local: EngineStatus | null;
    online: EngineStatus | null;
  };
  model: EngineStatus | null;
  limits: {
    max_text_length: number;
    rate_limit_per_minute: number;
    max_concurrent_generations: number;
  };
}

export interface GenerationRecord {
  id: string;
  engine: string;
  engine_label: string;
  voice: string;
  voice_label: string;
  format: "wav" | "mp3" | string;
  mime_type: string;
  audio_url: string;
  download_url: string;
  duration_sec: number;
  size_bytes: number;
  sample_rate: number;
  text_preview: string;
  text_length: number;
  preset: string;
  speed: number;
  pitch: number;
  volume: number;
  warnings: string[];
  effect_note: string;
  created_at: string;
  elapsed_sec: number;
  metadata: Record<string, unknown>;
}

export interface HistoryResponse {
  items: GenerationRecord[];
  count: number;
}

export interface GeneratePayload {
  text: string;
  engine: string;
  voice: string;
  preset: string;
  speed: number;
  pitch: number;
  volume: number;
  intensity?: number;
  format: "wav" | "mp3";
}

export interface ApiErrorShape {
  error?: {
    code?: string;
    message?: string;
    details?: Record<string, unknown>;
  };
  detail?: string;
}

export type GenerationStatus = "idle" | "generating" | "success" | "error";
