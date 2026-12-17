import type { ChatRequest, Citation, Step, StepState, StreamEvent, UiBlock } from "./types";

export type Block = UiBlock | { id: string; component: "Text"; text: string };

export type Turn = {
  id: number;
  user: string;
  blocks: Block[];
  steps: Partial<Record<Step, StepState>>;
  citations: Citation[];
  status: "streaming" | "done" | "error";
};

export type ChatState = {
  turns: Turn[];
  /** The turn that receives stream events. */
  activeId: number | null;
  /** The last request, kept for the retry button. */
  request: ChatRequest | null;
};

export type ChatAction =
  | { type: "start"; request: ChatRequest }
  | { type: "retry" }
  | { type: "fail" }
  | { type: "event"; event: StreamEvent };

export const initialState: ChatState = { turns: [], activeId: null, request: null };

export function chatReducer(state: ChatState, action: ChatAction): ChatState {
  switch (action.type) {
    case "start": {
      const { request } = action;
      if (request.kind === "message") {
        const turn: Turn = {
          id: state.turns.length + 1,
          user: request.message,
          blocks: [],
          steps: {},
          citations: [],
          status: "streaming",
        };
        // A new message stops the answer that is still streaming. What it already showed stays.
        const earlier = state.turns.map((old): Turn => (old.status === "streaming" ? { ...old, status: "done" } : old));
        return { turns: [...earlier, turn], activeId: turn.id, request };
      }
      return restart({ ...state, activeId: request.turnId, request });
    }
    case "retry":
      return restart(state);
    case "fail":
      return updateActive(state, (turn) => ({ ...turn, status: "error" }));
    case "event":
      return applyEvent(state, action.event);
  }
}

/** Clears what the current request produced. A pick keeps everything up to its picker and collapses it. */
function restart(state: ChatState): ChatState {
  const { request } = state;
  if (!request) return state;
  return updateActive(state, (turn) => {
    const cleared: Turn = { ...turn, blocks: [], steps: {}, citations: [], status: "streaming" };
    if (request.kind === "message") return cleared;
    const index = turn.blocks.findIndex((block) => block.id === request.pickerId);
    const picker = turn.blocks[index];
    if (picker?.component !== "CandidatePicker") return cleared;
    const picked: Block = { ...picker, props: { ...picker.props, selected_id: request.institutionId } };
    return { ...cleared, blocks: [...turn.blocks.slice(0, index), picked] };
  });
}

function applyEvent(state: ChatState, streamEvent: StreamEvent): ChatState {
  if (!isWellFormed(streamEvent)) {
    console.warn("Ignored malformed event", streamEvent);
    return state;
  }
  const { event, data } = streamEvent;
  switch (event) {
    case "text_delta":
      return updateActive(state, (turn) => {
        const last = turn.blocks.at(-1);
        return last?.component === "Text"
          ? { ...turn, blocks: [...turn.blocks.slice(0, -1), { ...last, text: last.text + data.text }] }
          : {
              ...turn,
              blocks: [...turn.blocks, { id: `text-${turn.blocks.length}`, component: "Text", text: data.text }],
            };
      });
    case "tool_status":
      return updateActive(state, (turn) => ({ ...turn, steps: { ...turn.steps, [data.step]: data.state } }));
    case "ui":
      // Ids are matched inside the active turn only, so a backend may reuse "verdict-1" in a later answer.
      return updateActive(state, (turn) => ({
        ...turn,
        blocks: turn.blocks.some((block) => block.id === data.id)
          ? turn.blocks.map((block) => (block.id === data.id ? replaceUi(block, data) : block))
          : [...turn.blocks, data],
      }));
    case "citations":
      return updateActive(state, (turn) => ({ ...turn, citations: data.items }));
    case "done":
      return updateActive(state, (turn) => ({ ...turn, status: "done" }));
    default:
      console.warn("Ignored unknown event", event);
      return state;
  }
}

/** A picker that is sent again without `selected_id` stays collapsed. */
function replaceUi(old: Block, next: UiBlock): Block {
  if (old.component !== "CandidatePicker" || next.component !== "CandidatePicker") return next;
  return { ...next, props: { ...next.props, selected_id: next.props.selected_id ?? old.props.selected_id } };
}

/** Checks the fields the UI depends on, so a bad event is skipped instead of crashing the page. */
function isWellFormed({ event, data }: StreamEvent): boolean {
  if (event === "done") return true;
  if (typeof data !== "object" || data === null) return false;
  switch (event) {
    case "text_delta":
      return typeof data.text === "string";
    case "tool_status":
      return data.state === "running" || data.state === "done";
    case "ui":
      return isKnownUi(data);
    case "citations":
      return Array.isArray(data.items);
    default:
      return true; // unknown events are reported by applyEvent
  }
}

function isKnownUi({ component, props }: UiBlock): boolean {
  switch (component) {
    case "CandidatePicker":
      return Array.isArray(props?.institution_candidates);
    case "VerdictCard":
      return Array.isArray(props?.checks);
    case "PointsCard":
      return Array.isArray(props?.breakdown) && Number.isInteger(props.threshold);
    default:
      return false;
  }
}

function updateActive(state: ChatState, update: (turn: Turn) => Turn): ChatState {
  return { ...state, turns: state.turns.map((turn) => (turn.id === state.activeId ? update(turn) : turn)) };
}
