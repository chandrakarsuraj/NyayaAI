import type {
  ConversationHistory,
  ConversationListResponse,
  ConversationMetadata,
  HomeResponse,
} from "../types/api";
import { consumeSseStream } from "./sse";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/+$/, "");
const API_PREFIX = "/api/v1";

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export type TokenProvider = () => Promise<string>;

function apiUrl(path: string): string {
  return `${API_BASE_URL}${API_PREFIX}${path}`;
}

async function errorFromResponse(response: Response): Promise<ApiError> {
  let message = `The NyayaAI API returned an error (HTTP ${response.status}).`;
  try {
    const body: unknown = await response.json();
    if (
      typeof body === "object" &&
      body !== null &&
      "detail" in body &&
      typeof body.detail === "string"
    ) {
      message = body.detail;
    }
  } catch {
    // Keep the status-based message when the response isn't JSON.
  }
  return new ApiError(response.status, message);
}

async function authenticatedFetch(
  path: string,
  getIdToken: TokenProvider,
  init: RequestInit = {},
): Promise<Response> {
  const token = await getIdToken();
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(apiUrl(path), { ...init, headers });
  if (!response.ok) throw await errorFromResponse(response);
  return response;
}

async function requestJson<T>(
  path: string,
  getIdToken: TokenProvider,
  init?: RequestInit,
): Promise<T> {
  const headers = new Headers(init?.headers);
  headers.set("Accept", "application/json");
  const response = await authenticatedFetch(path, getIdToken, { ...init, headers });
  return (await response.json()) as T;
}

export function getHome(getIdToken: TokenProvider): Promise<HomeResponse> {
  return requestJson<HomeResponse>("/home", getIdToken);
}

export function createConversation(
  getIdToken: TokenProvider,
): Promise<ConversationMetadata> {
  return requestJson<ConversationMetadata>("/conversations", getIdToken, {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export function listConversations(
  getIdToken: TokenProvider,
  offset = 0,
  limit = 100,
): Promise<ConversationListResponse> {
  const query = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  return requestJson<ConversationListResponse>(
    `/conversations?${query.toString()}`,
    getIdToken,
  );
}

export function getConversation(
  getIdToken: TokenProvider,
  threadId: string,
  signal?: AbortSignal,
): Promise<ConversationHistory> {
  return requestJson<ConversationHistory>(
    `/conversations/${encodeURIComponent(threadId)}`,
    getIdToken,
    { signal },
  );
}

export interface StreamChatOptions {
  getIdToken: TokenProvider;
  threadId: string;
  message: string;
  signal: AbortSignal;
  onData: (text: string) => void;
}

export async function streamChat({
  getIdToken,
  threadId,
  message,
  signal,
  onData,
}: StreamChatOptions): Promise<void> {
  const response = await authenticatedFetch("/chat", getIdToken, {
    method: "POST",
    headers: { Accept: "text/event-stream" },
    body: JSON.stringify({ message, thread_id: threadId }),
    signal,
  });

  if (!response.headers.get("content-type")?.includes("text/event-stream")) {
    throw new Error("The chat API returned an invalid response format.");
  }
  if (!response.body) throw new Error("The chat API returned an empty stream.");

  await consumeSseStream(response.body, onData);
}
