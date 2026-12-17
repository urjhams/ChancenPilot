import { useEffect, useRef } from "react";
import type { Block, ChatState, Turn } from "@/lib/chat-reducer";
import { CandidatePicker } from "./CandidatePicker";
import { Checklist } from "./Checklist";
import { CitationChips } from "./CitationChips";
import { PointsCard } from "./PointsCard";
import { ToolProgress } from "./ToolProgress";
import { VerdictCard } from "./VerdictCard";
import { Welcome } from "./Welcome";

type Props = {
  state: ChatState;
  busy: boolean;
  onSend: (message: string) => void;
  onPick: (pickerId: string, institutionId: string) => void;
  onRetry: () => void;
  onTypeName: () => void;
};

export function MessageList({ state, ...actions }: Props) {
  const listRef = useRef<HTMLDivElement>(null);

  // Follow the answer, but stop once its start reaches the top, so a long answer is read from its beginning.
  useEffect(() => {
    const list = listRef.current;
    const { request, activeId } = state;
    if (!list || !request) return;
    const anchorId = request.kind === "pick" ? `block-${request.pickerId}` : `turn-${activeId}`;
    const anchor = document.getElementById(anchorId);
    if (!anchor) return;
    const anchorTop = anchor.getBoundingClientRect().top - list.getBoundingClientRect().top + list.scrollTop;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    list.scrollTo({
      top: Math.min(anchorTop - 8, list.scrollHeight - list.clientHeight),
      behavior: reduced ? "auto" : "smooth",
    });
  }, [state]);

  return (
    <div ref={listRef} role="log" aria-label="Conversation" className="relative min-h-0 flex-1 overflow-y-auto">
      {state.turns.length === 0 ? (
        <Welcome onSend={actions.onSend} />
      ) : (
        <div className="flex flex-col gap-6 px-4 py-4">
          {state.turns.map((turn) => (
            <TurnView key={turn.id} turn={turn} isActive={turn.id === state.activeId} {...actions} />
          ))}
        </div>
      )}
    </div>
  );
}

type TurnProps = Omit<Props, "state" | "onSend"> & { turn: Turn; isActive: boolean };

function TurnView({ turn, isActive, busy, onPick, onRetry, onTypeName }: TurnProps) {
  const streaming = turn.status === "streaming";
  const hasRouteA = turn.blocks.some((block) => block.component === "VerdictCard" && block.props.route === "A");
  const hasPoints = turn.blocks.some((block) => block.component === "PointsCard");

  function renderBlock(block: Block) {
    switch (block.component) {
      case "Text":
        return (
          <p className="w-fit max-w-[90%] rounded-card rounded-bl-tail border border-line bg-surface px-4 py-2.5 whitespace-pre-wrap">
            {block.text}
          </p>
        );
      case "CandidatePicker":
        return (
          <CandidatePicker
            data={block.props}
            busy={busy}
            onPick={(institutionId) => onPick(block.id, institutionId)}
            onTypeName={onTypeName}
          />
        );
      case "VerdictCard":
        return <VerdictCard data={block.props} citations={turn.citations} />;
      case "PointsCard":
        return <PointsCard data={block.props} />;
    }
  }

  return (
    <div id={`turn-${turn.id}`} aria-busy={streaming} className="flex flex-col gap-3">
      <p className="ml-auto w-fit max-w-[85%] rounded-card rounded-br-tail bg-ink px-4 py-2.5 wrap-anywhere whitespace-pre-wrap text-surface">
        {turn.user}
      </p>
      {turn.blocks.map((block) => (
        <div key={block.id} id={`block-${block.id}`}>
          {renderBlock(block)}
        </div>
      ))}
      {hasRouteA && (hasPoints || !streaming) && <Checklist />}
      {streaming && <ToolProgress steps={turn.steps} />}
      <CitationChips items={turn.citations} />
      {turn.status === "error" && (
        <div role="alert" className="flex flex-col items-start gap-2">
          <p className="text-row text-ink-2">Something went wrong. Try again.</p>
          {isActive && (
            <button
              type="button"
              onClick={onRetry}
              className="min-h-11 rounded-option border border-accent-line bg-surface px-4 text-row font-medium text-accent hover:bg-accent-tint"
            >
              Retry
            </button>
          )}
        </div>
      )}
    </div>
  );
}
