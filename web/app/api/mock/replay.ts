// HACK: demo mock. Replays fictional fixtures as SSE in place of the real backend.
import { readFile } from "node:fs/promises";
import path from "node:path";

export type FixtureLine = { on: "message" | "pick_institution"; event: string; data: unknown };

export async function loadFixture(name: "demo" | "followup", on: FixtureLine["on"]): Promise<FixtureLine[]> {
  const text = await readFile(path.join(process.cwd(), "fixtures", `${name}.jsonl`), "utf8");
  return text
    .split("\n")
    .filter(Boolean)
    .map((line) => JSON.parse(line) as FixtureLine)
    .filter((line) => line.on === on); // also drops the sample-data note
}

export function replay(lines: FixtureLine[], onFinished?: () => void): Response {
  const encoder = new TextEncoder();
  let next = 0;
  const body = new ReadableStream<Uint8Array>({
    async pull(controller) {
      const line = lines[next++];
      if (!line) return controller.close();
      await new Promise((resolve) => setTimeout(resolve, 40 + Math.random() * 80));
      if (next === lines.length) onFinished?.();
      controller.enqueue(encoder.encode(`event: ${line.event}\ndata: ${JSON.stringify(line.data)}\n\n`));
    },
  });
  return new Response(body, {
    headers: { "Content-Type": "text/event-stream; charset=utf-8", "Cache-Control": "no-cache, no-transform" },
  });
}
