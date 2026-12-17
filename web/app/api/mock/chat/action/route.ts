import type { CandidatePickerProps } from "@/lib/types";
import { type FixtureLine, loadFixture, replay } from "../../replay";

export async function POST(request: Request) {
  const body = await request.json().catch(() => null);
  if (body?.action !== "pick_institution") {
    return Response.json({ error: "unsupported action" }, { status: 400 });
  }

  const lines = await loadFixture("demo", "pick_institution");
  const picker = lines.find((line) => line.event === "ui")?.data as { props: CandidatePickerProps };
  const picked = picker.props.institution_candidates.find(({ id }) => id === body.payload?.id);
  if (!picked) return Response.json({ error: "unknown institution" }, { status: 400 });

  // HACK: both sample universities get the same verdict, with the picked name filled in.
  const filled = JSON.stringify(lines).replaceAll("{{id}}", picked.id).replaceAll("{{name}}", picked.name);
  return replay(JSON.parse(filled) as FixtureLine[]);
}
