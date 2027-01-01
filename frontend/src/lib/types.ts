/** The shapes the API returns. Kept in step with the backend by hand. */

export type FormField =
  | "driver_age"
  | "years_licensed"
  | "accidents_3y"
  | "citations_3y"
  | "annual_miles"
  | "vehicle_use"
  | "vehicle_value"
  | "coverage";

export type CaseStatus =
  "RUNNING" | "AWAITING_INFO" | "AWAITING_REVIEW" | "APPROVED" | "DECLINED";

export type Outcome = "AUTO_APPROVE" | "REQUEST_INFO" | "REFER";
export type Tier = "LOW" | "MEDIUM" | "HIGH";
export type Role = "broker" | "underwriter";
export type ReviewAction = "approve" | "decline" | "request_info";
export type FieldValue = number | string;

export type User = { name: string; role: Role };

export type QuoteForm = { applicant_ref: string } & Partial<
  Record<FormField, FieldValue | null>
>;

export type Submission = { form: QuoteForm; broker_note: string };

export type Evidence = {
  source: "note" | "form" | "guideline" | "prior_quote";
  ref: string;
  quote: string;
};

export type Finding = {
  id: string;
  claim: string;
  severity: "material" | "minor";
  evidence: Evidence[];
};

export type CheckedFinding = {
  finding: Finding;
  verdict: {
    finding_id: string;
    verdict: "supported" | "not_supported" | "unsure";
    reason: string;
  };
  origin: "investigator" | "critic";
};

export type RuleHit = {
  rule_id: string;
  points: number;
  explanation: string;
};

export type Risk = { points: number; tier: Tier; hits: RuleHit[] };

export type Review = {
  reviewer: string;
  action: ReviewAction;
  note: string;
  fields: FormField[];
  at: string;
};

export type Amendment = {
  field: FormField;
  before: FieldValue | null;
  after: FieldValue;
  by: string;
  at: string;
};

export type Conflict = {
  field: FormField;
  form_value: FieldValue | null;
  note_value: FieldValue;
  quote: string;
};

export type Change = {
  field: FormField;
  current: FieldValue;
  needed: FieldValue;
};

export type DecisionRecord = {
  case_id: string;
  applicant_ref: string;
  status: CaseStatus;
  outcome: Outcome;
  rules: RuleHit[];
  risk: Risk | null;
  closed_by: string | null;
  closed_at: string | null;
  form: QuoteForm;
  filled_from_note: FormField[];
  broker_note: string;
  conflicts: Conflict[];
  amendments: Amendment[];
  info_needed: FormField[];
  findings: CheckedFinding[];
  dropped: CheckedFinding[];
  unchecked: Finding[];
  changes: Change[][];
  no_changes_reason: string | null;
  failure: string | null;
  reviews: Review[];
  usage: {
    input_tokens: number;
    output_tokens: number;
    requests: number;
    tool_calls: number;
    seconds: number;
  };
  model: string;
  prompt_version: string;
  trace_id: string | null;
  ai_summary: string | null;
};

export type StageUsage = {
  stage: string;
  requests: number;
  tool_calls: string[];
  seconds: number;
};

export type CaseDetail = {
  id: string;
  status: CaseStatus;
  submission: Submission;
  created_by: string;
  created_at: string;
  updated_at: string;
  version: number;
  extraction: { contains_instructions: boolean } | null;
  investigation: { findings: Finding[]; summary: string } | null;
  checked: CheckedFinding[] | null;
  decision: { outcome: Outcome; risk: Risk | null } | null;
  failure: string | null;
  usage: StageUsage[];
  info_needed: FormField[];
  record: DecisionRecord | null;
};

export type CaseSummary = {
  id: string;
  status: CaseStatus;
  applicant_ref: string;
  outcome: Outcome | null;
  created_by: string;
  created_at: string;
  updated_at: string;
  version: number;
};

export type Rate = {
  successes: number;
  total: number;
  rate: number | null;
  low: number;
  high: number;
};

export type ArmReport = {
  false_approvals: Rate;
  correct_decisions: Rate;
  correct_rules: Rate;
  correct_facts: Rate;
  findings_found: Rate;
  expected_tools: Rate;
  failures: Rate;
  requests: number;
  input_tokens: number;
  output_tokens: number;
  cost_usd: number | null;
  seconds_median: number | null;
};

export type EvalReport = {
  status: "COMPLETE" | "INCOMPLETE";
  split: string;
  model: string;
  prompt_version: string;
  created_at: string;
  runs_done: number;
  runs_planned: number;
  arms: Record<string, ArmReport>;
  cases: { case_id: string }[];
  limitations: string[];
};
