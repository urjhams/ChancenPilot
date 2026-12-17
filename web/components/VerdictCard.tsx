import type { Check, Citation, Route, VerdictCardProps } from "@/lib/types";
import { CitationChips } from "./CitationChips";
import { AlertIcon, CheckIcon, CrossIcon } from "./icons";

const ROUTES: Record<Route, { pill: string; title: string; ok: boolean }> = {
  A: { pill: "You likely qualify", title: "Route A: your degree counts in Germany. No points needed.", ok: true },
  B: { pill: "You likely qualify", title: "Route B: you qualify with points.", ok: true },
  none: { pill: "Not yet", title: "You do not qualify yet.", ok: false },
};

const STATUS = {
  pass: { Icon: CheckIcon, color: "text-pass", label: "Passed" },
  unclear: { Icon: AlertIcon, color: "text-warn", label: "Unclear" },
  fail: { Icon: CrossIcon, color: "text-warn", label: "Not met" },
};

function describe({ key, values }: Check): { label: string; text: string } {
  const { name, status, rating, german_degree_type: german } = values ?? {};
  switch (key) {
    case "institution":
      return {
        label: "University",
        text: status ? `${name ?? "Your university"} is rated ${status} in anabin.` : (name ?? ""),
      };
    case "degree":
      return {
        label: "Degree",
        text:
          rating && german
            ? // anabin writes "Bachelor 3j" for a 3-year bachelor
              `${name ?? "Your degree"} is rated "${rating}" to a German ${german.replace(/ (\d)j$/, " ($1 years)")}.`
            : (name ?? ""),
      };
    default:
      return { label: key, text: Object.values(values ?? {}).filter(Boolean).join(" · ") };
  }
}

export function VerdictCard({ data, citations }: { data: VerdictCardProps; citations: Citation[] }) {
  const { pill, title, ok } = ROUTES[data.route] ?? ROUTES.none;
  const PillIcon = ok ? CheckIcon : AlertIcon;

  return (
    <section className="flex flex-col gap-3 rounded-card border border-line bg-surface p-4">
      <span
        className={`flex items-center gap-1 self-start rounded-chip px-2 py-1 text-meta font-semibold ${
          ok ? "bg-pass-tint text-pass" : "bg-warn-tint text-warn"
        }`}
      >
        <PillIcon className="size-3.5" />
        {pill}
      </span>
      <h3 className="text-card font-bold text-balance">{title}</h3>

      <ul className="flex flex-col gap-2">
        {data.checks.map((check, index) => {
          const { Icon, color, label: status } = STATUS[check.status] ?? STATUS.unclear;
          const { label, text } = describe(check);
          return (
            <li key={index} className="flex gap-3">
              <Icon className={`size-5 ${color}`} />
              <div className="min-w-0">
                <p className="text-row">
                  <span className="sr-only">{status}: </span>
                  <span className="font-semibold">{label}</span>
                  <span className="block text-ink-2">{text}</span>
                </p>
                <CitationChips items={citations.filter(({ id }) => check.citation_ids?.includes(id))} />
              </div>
            </li>
          );
        })}
      </ul>

      {data.route === "A" && (
        <p className="rounded-option bg-ground px-3 py-2 text-note text-ink-2">
          Print both anabin pages yourself. The visa office accepts them as proof.
        </p>
      )}
    </section>
  );
}
