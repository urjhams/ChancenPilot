import type { Citation } from "@/lib/types";
import { CitationChips, hasWebLink, ICONS } from "./CitationChips";
import { ChevronIcon, GuidanceIcon } from "./icons";

/** The references under an answer. Sources with a quote open to show the original text. */
export function Sources({ items }: { items: Citation[] }) {
  const safe = items.filter(hasWebLink);
  if (safe.length === 0) return null;
  const quoted = safe.filter(({ quote }) => quote);

  return (
    <section aria-label="Sources" className="flex flex-col gap-1">
      <h3 className="text-note font-semibold text-ink-2">Sources</h3>
      <CitationChips items={safe.filter(({ quote }) => !quote)} />
      {quoted.length > 0 && (
        <ul className="divide-y divide-line rounded-option border border-line bg-surface">
          {quoted.map(({ id, kind, label, title, quote, url }) => {
            const Icon = ICONS[kind] ?? GuidanceIcon;
            return (
              <li key={id}>
                <details className="group">
                  <summary className="flex min-h-11 cursor-pointer list-none items-center gap-2 rounded-option px-3 py-2 [&::-webkit-details-marker]:hidden">
                    <Icon className="size-4 text-accent" />
                    <span className="min-w-0 flex-1 text-note">
                      <span className="font-medium text-accent">{label}</span>
                      {title && <span className="block text-meta wrap-anywhere text-ink-3">{title}</span>}
                    </span>
                    <ChevronIcon className="size-4 text-ink-3 group-open:rotate-180" />
                  </summary>
                  <div className="px-3 pb-1">
                    <blockquote
                      lang="de"
                      tabIndex={0}
                      aria-label={`Text of ${label}`}
                      className="max-h-60 overflow-y-auto border-l-2 border-accent-line pl-3 text-note wrap-anywhere whitespace-pre-line text-ink-2"
                    >
                      {quote}
                    </blockquote>
                    <a
                      href={url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex min-h-11 w-fit items-center text-note font-medium text-accent underline"
                    >
                      Open official page
                      <span className="sr-only"> for {label}, opens in a new tab</span>
                    </a>
                  </div>
                </details>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
