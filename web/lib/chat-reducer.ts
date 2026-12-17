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
      const owner = state.turns.find((turn) => turn.blocks.some((block) => block.id === request.pickerId));
      return owner ? restart({ ...state, activeId: owner.id, request }) : state;
    }
    case "retry":
      return restart(state);
    case "fail":
      return updateActive(state, (turn) => ({ ...turn, status: "error" }));
    case "event":
      return applyEvent(state, action.event);
  }
}

/** Clears what the current request produced. A pick keeps everything up to its picker. */
function restart(state: ChatState): ChatState {
  const { request } = state;
  if (!request) return state;
  return updateActive(state, (turn) => {
    const keep =
      request.kind === "pick" ? turn.blocks.findIndex((block) => block.id === request.pickerId) + 1 : 0;
    return { ...turn, blocks: turn.blocks.slice(0, keep), steps: {}, citations: [], status: "streaming" };
  });
}

function applyEvent(state: ChatState, { event, data }: StreamEvent): ChatState {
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
    case "ui": {
      if (!isKnownUi(data)) {
        console.warn("Ignored unknown or malformed component", data);
        return state;
      }
      const exists = state.turns.some((turn) => turn.blocks.some((block) => block.id === data.id));
      if (!exists) return updateActive(state, (turn) => ({ ...turn, blocks: [...turn.blocks, data] }));
      return {
        ...state,
        turns: state.turns.map((turn) => ({
          ...turn,
          blocks: turn.blocks.map((block) => (block.id === data.id ? data : block)),
        })),
      };
    }
    case "citations":
      return updateActive(state, (turn) => ({ ...turn, citations: data.items }));
    case "done":
      return updateActive(state, (turn) => ({ ...turn, status: "done" }));
    default:
      console.warn("Ignored unknown event", event);
      return state;
  }
}

/** Checks the fields the cards loop over, so a bad payload cannot crash the page. */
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
