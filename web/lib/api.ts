import { readSse } from "./sse";
import type { ChatRequest, StreamEvent } from "./types";

// HACK: phase 1 always talks to the local mock. Phase 2 reads NEXT_PUBLIC_API_URL.
const BASE_URL = "/api/mock";

let sessionId: string | undefined;

function getSessionId(): string {
  // Not crypto.randomUUID(): it is missing when a phone opens the demo over plain http.
  sessionId ??= Array.from(crypto.getRandomValues(new Uint8Array(16)), (byte) =>
    byte.toString(16).padStart(2, "0"),
  ).join("");
  return sessionId;
}

/** Sends one request and yields its events. Throws if the stream ends before `done`. */
export async function* streamChat(request: ChatRequest): AsyncGenerator<StreamEvent> {
  const session_id = getSessionId();
  const [path, body] =
    request.kind === "message"
      ? ["/chat", { session_id, message: request.message }]
      : ["/chat/action", { session_id, action: "pick_institution", payload: { id: request.institutionId } }];

  const response = await fetch(BASE_URL + path, {
    method: "POST",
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
