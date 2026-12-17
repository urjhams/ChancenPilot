import { ListIcon, PointsIcon, SchoolIcon } from "./icons";

const ROWS = [
  { Icon: SchoolIcon, title: "Your university and degree", text: "How anabin rates them" },
  { Icon: PointsIcon, title: "Your points", text: "How many you have, and why" },
  { Icon: ListIcon, title: "What to prepare", text: "The documents you need next" },
];

const SUGGESTIONS = [
  { text: "我是华工毕业的", lang: "zh-CN" },
  { text: "Is my university recognized?", lang: "en" },
  { text: "How do the points work?", lang: "en" },
];

export function Welcome({ onSend }: { onSend: (message: string) => void }) {
  return (
    <div className="flex min-h-full flex-col justify-center gap-5 py-6">
      <div className="flex flex-col items-start gap-3 px-4">
        <span className="rounded-chip border border-accent-line bg-accent-tint px-2 py-1 text-meta font-medium text-accent">
          Chancenkarte · §20a AufenthG
        </span>
        <h2 className="text-title font-bold text-balance">Can you move to Germany to look for work?</h2>
        <p className="text-ink-2">
          Tell me what you studied, your languages and your work experience. I check the Opportunity Card rules
          and show you the sources.
        </p>
      </div>

      <ul className="mx-4 divide-y divide-line rounded-card border border-line bg-surface px-4">
        {ROWS.map(({ Icon, title, text }) => (
          <li key={title} className="flex items-center gap-3 py-3">
            <Icon className="size-6 text-accent" />
            <div>
              <p className="text-row font-semibold">{title}</p>
              <p className="text-note text-ink-3">{text}</p>
            </div>
          </li>
        ))}
      </ul>

      <ul aria-label="Example questions" className="flex gap-2 overflow-x-auto px-4 py-1 scrollbar-none">
        {SUGGESTIONS.map(({ text, lang }) => (
          <li key={text} className="shrink-0">
            <button
              type="button"
              lang={lang}
              onClick={() => onSend(text)}
              className="min-h-11 rounded-option border border-accent-line bg-surface px-4 text-row font-medium text-accent hover:bg-accent-tint"
            >
              {text}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
