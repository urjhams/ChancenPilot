import type { PointsCardProps } from "@/lib/types";
import { AlertIcon } from "./icons";

// §20b Abs. 1 AufenthG, in the order of the law.
const LABELS: Record<string, string> = {
  partial_recognition: "Partly recognized qualification",
  german_b2: "German B2 or higher",
  german_b1: "German B1",
  german_a2: "German A2",
  english_c1: "English C1",
  experience_5_in_7: "5+ years of work in the last 7",
  experience_2_in_5: "2+ years of work in the last 5",
  shortage_occupation: "Shortage occupation",
  age_35_or_under: "Age 35 or under",
  age_36_to_40: "Age 36 to 40",
  prior_stay: "Earlier stay in Germany",
  spouse: "Partner applies too",
};

export function PointsCard({ data }: { data: PointsCardProps }) {
  const { route, points, threshold, breakdown } = data;
  const total = `${points} of ${threshold}`;

  return (
    <section className="flex flex-col gap-3 rounded-card border border-line bg-surface p-4">
      <div className="flex items-baseline justify-between gap-3">
        <h3 className="text-card font-bold">{route === "A" ? "Backup: points route" : "Your points"}</h3>
        <p className="shrink-0 text-card font-bold text-accent">{total}</p>
      </div>

      <div role="img" aria-label={`${total} points`} className="flex gap-1">
        {Array.from({ length: threshold }, (_, index) => (
          <span key={index} className={`h-2 flex-1 rounded-tail ${index < points ? "bg-accent" : "bg-line"}`} />
        ))}
      </div>

      <ul className="divide-y divide-line">
        {breakdown.map(({ criterion, points: value, legal_ref, needs_proof }) => (
          <li key={criterion} className="flex items-center gap-3 py-2.5">
            <div className="min-w-0 flex-1">
              <p className="text-row font-medium">{LABELS[criterion] ?? criterion.replaceAll("_", " ")}</p>
              <p className="text-meta text-ink-3">{legal_ref}</p>
            </div>
            {needs_proof && (
              <span className="flex items-center gap-1 rounded-chip bg-warn-tint px-2 py-1 text-meta font-semibold text-warn">
                <AlertIcon className="size-3" />
                Needs proof
              </span>
            )}
            <p className="w-7 text-right font-bold">+{value}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
