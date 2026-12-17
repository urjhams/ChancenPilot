import { useState } from "react";
import type { AnabinStatus, CandidatePickerProps } from "@/lib/types";
import { AlertIcon, CheckIcon, CrossIcon } from "./icons";

const COUNTS: Record<number, string> = {
  1: "One university matches",
  2: "Two universities match",
  3: "Three universities match",
};

type Props = {
  data: CandidatePickerProps;
  busy: boolean;
  onPick: (institutionId: string) => void;
  onTypeName: () => void;
};

export function CandidatePicker({ data, busy, onPick, onTypeName }: Props) {
  const [reopened, setReopened] = useState(false);
  const { institution_candidates: candidates, selected_id, query, fetched_at } = data;
  const selected = candidates.find(({ id }) => id === selected_id);

  if (selected && !reopened) {
    return (
      <div className="flex items-center gap-2 rounded-card border border-line bg-surface py-1 pr-1 pl-4">
        <CheckIcon className="size-5 text-pass" />
        <p className="min-w-0 flex-1 text-row font-semibold">{selected.name}</p>
        <button
          type="button"
          aria-label="Change university"
          disabled={busy}
          onClick={() => setReopened(true)}
          className="min-h-11 rounded-option px-3 text-row font-medium text-accent hover:bg-accent-tint disabled:text-ink-3"
        >
          Change
        </button>
      </div>
    );
  }

  return (
    <section className="flex flex-col gap-3 rounded-card border border-line bg-surface p-4">
      <h3 className="font-semibold">
        {COUNTS[candidates.length] ?? `${candidates.length} universities match`} {query}.{" "}
        {candidates.length === 1 ? "Is this it?" : "Which one?"}
      </h3>
      <ul className="flex flex-col gap-2">
        {candidates.map(({ id, name, name_local, city, status }) => (
          <li key={id}>
            <button
              type="button"
              disabled={busy}
              onClick={() => {
                setReopened(false);
                onPick(id);
              }}
              className="flex min-h-11 w-full items-center gap-3 rounded-option border border-line px-3 py-2.5 text-left hover:border-accent hover:bg-accent-tint disabled:pointer-events-none"
            >
              <span className="min-w-0 flex-1">
                <span className="block text-row font-semibold">{name}</span>
                <span className="block text-note text-ink-3">
                  {name_local && <span lang="zh-CN">{name_local}</span>}
                  {name_local && city && " · "}
                  {city}
                </span>
              </span>
              <StatusBadge status={status} />
            </button>
          </li>
        ))}
      </ul>
      <button
        type="button"
        onClick={onTypeName}
        className="min-h-11 rounded-option border border-dashed border-ink-3 px-3 text-row font-medium text-ink-2 hover:bg-ground"
      >
        Neither, let me type the full name
      </button>
      <p className="text-meta text-ink-3">anabin snapshot of {fetched_at}</p>
    </section>
  );
}

function StatusBadge({ status }: { status: AnabinStatus }) {
  const [Icon, color] =
    status === "H+"
      ? [CheckIcon, "bg-pass-tint text-pass"]
      : status === "H-"
        ? [CrossIcon, "bg-line text-ink-2"]
        : [AlertIcon, "bg-warn-tint text-warn"];
  return (
    <span className={`flex items-center gap-1 rounded-chip px-2 py-1 text-meta font-semibold ${color}`}>
      <Icon className="size-3" />
      {status ?? "No status"}
    </span>
  );
}
