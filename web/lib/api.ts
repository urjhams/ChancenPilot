import { readSse } from "./sse";
import type { ChatRequest, StreamEvent } from "./types";

const MOCK_URL = "/api/mock";

/** The real backend if NEXT_PUBLIC_API_URL is set, else the mock. `?mock=1` always forces the mock. */
function getBaseUrl(): string {
  if (new URLSearchParams(window.location.search).get("mock") === "1") return MOCK_URL;
  return process.env.NEXT_PUBLIC_API_URL?.replace(/\/+$/, "") || MOCK_URL;
}

let sessionId: string | undefined;

function getSessionId(): string {
  // Not crypto.randomUUID(): it is missing when a phone opens the demo over plain http.
  sessionId ??= Array.from(crypto.getRandomValues(new Uint8Array(16)), (byte) =>
    byte.toString(16).padStart(2, "0"),
  ).join("");
  return sessionId;
}

/** Sends one request and yields its events. Throws if the stream ends before `done`. */
export async function* streamChat(request: ChatRequest, signal: AbortSignal): AsyncGenerator<StreamEvent> {
  const session_id = getSessionId();
  const [path, body] =
    request.kind === "message"
      ? ["/chat", { session_id, message: request.message }]
      : ["/chat/action", { session_id, action: "pick_institution", payload: { id: request.institutionId } }];

  const response = await fetch(getBaseUrl() + path, {
    method: "POST",
    signal,
    headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
    body: JSON.stringify(body),
  });
  if (!response.ok || !response.body) throw new Error(`Chat request failed: ${response.status}`);

  for await (const { event, data } of readSse(response.body)) {
    let parsed: unknown;
    try {
      parsed = JSON.parse(data);
    } catch {
      console.warn("Ignored event with invalid JSON", event);
      continue;
    }
    // The reducer ignores event names and components it does not know.
    yield { event, data: parsed } as StreamEvent;
    if (event === "done") return;
  }
  throw new Error("Chat stream ended early");
}
