import { describe, expect, it } from "vitest";
import { createSseParser, readSse } from "./sse";

describe("createSseParser", () => {
  it("parses several events from one chunk", () => {
    const push = createSseParser();
    expect(push('event: text_delta\ndata: {"text":"a"}\n\nevent: done\ndata: {}\n\n')).toEqual([
      { event: "text_delta", data: '{"text":"a"}' },
      { event: "done", data: "{}" },
    ]);
  });

  it.each(["\n", "\r\n", "\r"])("gives the same result for every split with line ending %j", (eol) => {
    const raw = ["event: ui", 'data: {"id":"1"}', "", "event: done", "data: {}", "", ""].join(eol);
    for (let cut = 0; cut <= raw.length; cut++) {
      const push = createSseParser();
      // The extra comment line releases a final \r that is waiting for a possible \n.
      const got = [...push(raw.slice(0, cut)), ...push(raw.slice(cut)), ...push(": end" + eol)];
      expect(got).toEqual([
        { event: "ui", data: '{"id":"1"}' },
        { event: "done", data: "{}" },
      ]);
    }
  });

  it("joins data lines, skips comments and defaults the event name", () => {
    const push = createSseParser();
    expect(push(": ping\n\ndata: a\ndata:b\n\n")).toEqual([{ event: "message", data: "a\nb" }]);
  });

  it("holds back an event that is not finished", () => {
    const push = createSseParser();
    expect(push("event: done\ndata: {}\n")).toEqual([]);
    expect(push("\n")).toEqual([{ event: "done", data: "{}" }]);
  });
});

describe("readSse", () => {
  it("keeps Chinese text intact when bytes are split", async () => {
    const bytes = new TextEncoder().encode("data: 华中科技大学\n\n");
    const body = new ReadableStream<Uint8Array>({
      start(controller) {
        for (const byte of bytes) controller.enqueue(Uint8Array.of(byte));
        controller.close();
      },
    });
    const got = [];
    for await (const message of readSse(body)) got.push(message);
    expect(got).toEqual([{ event: "message", data: "华中科技大学" }]);
  });
});
