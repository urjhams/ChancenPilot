import { CompassIcon } from "./icons";

export function Header() {
  return (
    <header className="flex items-center gap-3 border-b border-line bg-surface px-4 py-3">
      <span className="grid size-10 place-items-center rounded-option bg-accent text-surface">
        <CompassIcon className="size-6" />
      </span>
      <div>
        <h1 className="text-body font-bold">ChancenPilot</h1>
        <p className="text-meta text-ink-3">Opportunity Card check</p>
      </div>
    </header>
  );
}
