export type Step = "profile" | "anabin_lookup" | "points_calculator" | "legal_search";
export type StepState = "running" | "done";
export type AnabinStatus = "H+" | "H+/-" | "H-" | null;
export type Route = "A" | "B" | "none";

export type Citation = {
  id: string;
  kind: "anabin" | "law" | "guidance";
  label: string;
  url: string;
  /** Heading and original German text of a law source. Sources without a quote show as a plain link. */
  title?: string;
  quote?: string;
};

export type Candidate = {
  id: string;
  name: string;
  name_local?: string | null;
  city?: string | null;
  status: AnabinStatus;
};

export type CandidatePickerProps = {
  mode: "choose";
  query: string;
  institution_candidates: Candidate[];
  fetched_at: string;
  /** The picked university. The reducer sets it when a pick starts, which collapses the picker. */
  selected_id?: string | null;
};

export type Check = {
  key: string;
  status: "pass" | "unclear" | "fail";
  /** institution: name, status. degree: name, rating, german_degree_type. Missing ones are left out of the text. */
  values?: Record<string, string | null>;
  citation_ids?: string[];
};

export type VerdictCardProps = { route: Route; checks: Check[] };

export type PointsRow = {
  criterion: string;
  points: number;
  legal_ref: string;
  needs_proof?: boolean;
};

export type PointsCardProps = {
  route: Route;
  points: number;
  threshold: number;
  breakdown: PointsRow[];
};

export type UiBlock = { id: string } & (
  | { component: "CandidatePicker"; props: CandidatePickerProps }
  | { component: "VerdictCard"; props: VerdictCardProps }
  | { component: "PointsCard"; props: PointsCardProps }
);

export type StreamEvent =
  | { event: "text_delta"; data: { text: string } }
  | { event: "tool_status"; data: { step: Step; state: StepState } }
  | { event: "ui"; data: UiBlock }
  | { event: "citations"; data: { items: Citation[] } }
  | { event: "done"; data: Record<string, never> };

export type ChatRequest =
  | { kind: "message"; message: string }
  | { kind: "pick"; turnId: number; pickerId: string; institutionId: string };
