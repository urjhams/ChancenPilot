import { loadFixture, replay } from "../replay";

// HACK: sessions live in memory. A session counts as started once its first answer
// was sent in full, so a retry of the first message replays the first fixture.
const started = new Set<string>();

export async function POST(request: Request) {
  const body = await request.json().catch(() => null);
  if (typeof body?.session_id !== "string" || typeof body?.message !== "string") {
    return Response.json({ error: "session_id and message are required" }, { status: 400 });
  }
  const { session_id } = body;
  const fixture = started.has(session_id) ? "followup" : "demo";
  return replay(await loadFixture(fixture, "message"), () => started.add(session_id));
}
