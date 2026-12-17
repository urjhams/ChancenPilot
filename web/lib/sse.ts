export type SseMessage = { event: string; data: string };

/** Incremental Server-Sent Events parser. Text may be cut at any position. */
export function createSseParser() {
  let buffer = "";
  let event = "";
  let data: string[] = [];

  return function push(chunk: string): SseMessage[] {
    buffer += chunk;
    const messages: SseMessage[] = [];

    for (;;) {
      const end = buffer.search(/[\r\n]/);
      if (end === -1) break;
      // A trailing \r may be the first half of \r\n, so wait for the next chunk.
      if (buffer[end] === "\r" && end === buffer.length - 1) break;

      const line = buffer.slice(0, end);
      buffer = buffer.slice(end + (buffer.startsWith("\r\n", end) ? 2 : 1));

      if (line === "") {
        if (data.length > 0) messages.push({ event: event || "message", data: data.join("\n") });
        event = "";
        data = [];
        continue;
      }

      const colon = line.indexOf(":");
      if (colon === 0) continue; // comment, used as keep-alive
      const field = colon === -1 ? line : line.slice(0, colon);
      const value = colon === -1 ? "" : line.slice(colon + 1).replace(/^ /, "");
      if (field === "event") event = value;
      else if (field === "data") data.push(value);
    }

    return messages;
  };
}

export async function* readSse(body: ReadableStream<Uint8Array>): AsyncGenerator<SseMessage> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  const push = createSseParser();
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) return;
      yield* push(decoder.decode(value, { stream: true }));
    }
  } finally {
    await reader.cancel().catch(() => {});
  }
}
