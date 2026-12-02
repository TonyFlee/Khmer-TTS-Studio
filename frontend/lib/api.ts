import type {
  ApiErrorShape,
  GeneratePayload,
  GenerationRecord,
  HealthResponse,
  HistoryResponse,
  VoicesResponse,
} from "./types";

export const API_BASE = (
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export class ApiRequestError extends Error {
  code: string;
  status: number;
  details: Record<string, unknown>;

  constructor(
    message: string,
    options: {
      code?: string;
      status?: number;
      details?: Record<string, unknown>;
    } = {},
  ) {
    super(message);
    this.name = "ApiRequestError";
    this.code = options.code ?? "request_failed";
    this.status = options.status ?? 0;
    this.details = options.details ?? {};
  }
}

export function resolveAudioUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path;
  return `${API_BASE}${path.startsWith("/") ? path : `/${path}`}`;
}

async function readError(response: Response): Promise<ApiRequestError> {
  let body: ApiErrorShape | null = null;
  try {
    body = (await response.json()) as ApiErrorShape;
  } catch {
    body = null;
  }
  const message =
    body?.error?.message ??
    body?.detail ??
    `Request failed with HTTP ${response.status}.`;
  return new ApiRequestError(message, {
    code: body?.error?.code ?? "http_error",
    status: response.status,
    details: body?.error?.details ?? {},
  });
}

async function request<T>(
  path: string,
  init: RequestInit = {},
  timeoutMs = 15_000,
): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(`${API_BASE}${path}`, {
      ...init,
      cache: "no-store",
      signal: controller.signal,
      headers: {
        Accept: "application/json",
        ...(init.body ? { "Content-Type": "application/json" } : {}),
        ...init.headers,
      },
    });
    if (!response.ok) {
      throw await readError(response);
    }
    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof ApiRequestError) throw error;
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiRequestError(
        "The backend did not respond in time. Check that it is running and try again.",
        { code: "timeout" },
      );
    }
    throw new ApiRequestError(
      `Could not reach the backend at ${API_BASE}. Start it with scripts\\start-backend.ps1.`,
      { code: "network_error" },
    );
  } finally {
    clearTimeout(timer);
  }
}

export function getHealth(): Promise<HealthResponse> {
  return request<HealthResponse>("/health", {}, 6_000);
}

export function getVoices(): Promise<VoicesResponse> {
  return request<VoicesResponse>("/voices", {}, 10_000);
}

export function generateSpeech(
  payload: GeneratePayload,
): Promise<GenerationRecord> {
  const body: Record<string, unknown> = { ...payload };
  if (body.intensity === undefined || body.intensity === null) {
    delete body.intensity;
  }
  return request<GenerationRecord>(
    "/api/tts/generate",
    { method: "POST", body: JSON.stringify(body) },
    180_000,
  );
}

export function getHistory(limit = 12): Promise<HistoryResponse> {
  return request<HistoryResponse>(`/api/tts/history?limit=${limit}`, {}, 10_000);
}

export async function deleteGeneration(id: string): Promise<void> {
  await request<{ deleted: string }>(
    `/api/tts/audio/${encodeURIComponent(id)}`,
    { method: "DELETE" },
    10_000,
  );
}
