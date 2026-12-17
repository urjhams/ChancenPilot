const ITEMS = [
  "anabin printouts for your university and your degree",
  "Degree certificate with certified translation",
  "Blocked account with EUR 1,091 per month (2026 amount)",
  "Health insurance",
  "Valid passport",
];

export function Checklist() {
  return (
    <section className="flex flex-col gap-3 rounded-card border border-line bg-surface p-4">
      <h3 className="text-card font-bold">What to prepare</h3>
      <ol className="flex flex-col gap-2.5">
        {ITEMS.map((item, index) => (
          <li key={item} className="flex gap-3 text-row">
            <span
              aria-hidden="true"
              className="grid size-5 shrink-0 place-items-center rounded-chip bg-accent-tint text-meta font-semibold text-accent"
            >
              {index + 1}
            </span>
            {item}
          </li>
        ))}
      </ol>
      <p className="text-note text-ink-3">Your embassy&apos;s own list is final.</p>
    </section>
  );
}
