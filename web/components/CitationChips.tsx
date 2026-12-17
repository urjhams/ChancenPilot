import type { Citation } from "@/lib/types";
import { GuidanceIcon, LawIcon, SchoolIcon } from "./icons";

export const ICONS = { anabin: SchoolIcon, law: LawIcon, guidance: GuidanceIcon };

/** A citation url must never run as a script. */
export const hasWebLink = ({ url }: Citation) => /^https?:\/\//i.test(url);

export function CitationChips({ items }: { items: Citation[] }) {
  const safe = items.filter(hasWebLink);
  if (safe.length === 0) return null;

  return (
    <ul aria-label="Sources" className="flex flex-wrap gap-x-2">
      {safe.map(({ id, kind, label, url }) => {
        const Icon = ICONS[kind] ?? GuidanceIcon;
        return (
          <li key={id}>
            {/* The link is 44 px high for touch, the visible chip inside is smaller. */}
            <a
              href={url}
              target="_blank"
              rel="noopener noreferrer"
              className="group flex min-h-11 items-center rounded-chip"
            >
              <span className="flex items-center gap-1.5 rounded-chip border border-accent-line bg-accent-tint px-2 py-1 text-meta font-medium text-accent group-hover:border-accent">
                <Icon className="size-3.5" />
                {label}
                <span className="sr-only">, opens in a new tab</span>
              </span>
            </a>
          </li>
        );
      })}
    </ul>
  );
}
