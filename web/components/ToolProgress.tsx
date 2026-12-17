import type { Step, StepState } from "@/lib/types";
import { CheckIcon, SpinnerIcon, WaitingIcon } from "./icons";

const LABELS: Record<Step, string> = {
  profile: "Reading your profile",
  anabin_lookup: "Looking up your university in anabin",
  points_calculator: "Counting your points",
  legal_search: "Checking the law",
};

// An eligibility check always runs these in order, so the ones ahead can show as waiting.
const CHECK_STEPS: Step[] = ["profile", "anabin_lookup", "points_calculator"];

const STATES = {
  done: { Icon: CheckIcon, icon: "text-pass", text: "text-ink-2", label: "done" },
  running: { Icon: SpinnerIcon, icon: "text-accent motion-safe:animate-spin", text: "font-medium", label: "running" },
  waiting: { Icon: WaitingIcon, icon: "text-ink-3", text: "text-ink-3", label: "waiting" },
};

export function ToolProgress({ steps }: { steps: Partial<Record<Step, StepState>> }) {
  const latest = CHECK_STEPS.findLastIndex((step) => steps[step]);
  const rows: { step: Step; state: keyof typeof STATES }[] =
    latest === -1
      ? []
      : CHECK_STEPS.map((step, index) => ({ step, state: steps[step] ?? (index < latest ? "done" : "waiting") }));
  if (steps.legal_search) rows.push({ step: "legal_search", state: steps.legal_search });

  return (
    <ul className="flex flex-col gap-2 rounded-card rounded-bl-tail border border-line bg-surface px-4 py-3 text-row">
      {rows.length === 0 && (
        <li className="flex items-center gap-2 font-medium">
          <SpinnerIcon className={`size-4 ${STATES.running.icon}`} />
          Reading your message
        </li>
      )}
      {rows.map(({ step, state }) => {
        const { Icon, icon, text, label } = STATES[state];
        return (
          <li key={step} className={`flex items-center gap-2 ${text}`}>
            <Icon className={`size-4 ${icon}`} />
            {LABELS[step]}
            <span className="sr-only">, {label}</span>
          </li>
        );
      })}
    </ul>
  );
}
