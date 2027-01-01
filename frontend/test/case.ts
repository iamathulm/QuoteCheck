import type { CaseDetail, DecisionRecord } from "../src/lib/types";

/** A case as the API returns it, still running unless told otherwise. */
export function caseDetail(changes: Partial<CaseDetail> = {}): CaseDetail {
  return {
    id: "abc",
    status: "RUNNING",
    submission: { form: { applicant_ref: "ALEX-1" }, broker_note: "" },
    created_by: "Asha",
    created_at: "2027-01-01T10:00:00Z",
    updated_at: "2027-01-01T10:00:00Z",
    version: 1,
    extraction: null,
    investigation: null,
    checked: null,
    decision: null,
    failure: null,
    usage: [],
    info_needed: [],
    record: null,
    ...changes,
  };
}

/** The decision record of a referred case. */
export function decisionRecord(
  changes: Partial<DecisionRecord> = {},
): DecisionRecord {
  return {
    case_id: "abc",
    applicant_ref: "ALEX-1",
    status: "AWAITING_REVIEW",
    outcome: "REFER",
    rules: [],
    risk: null,
    closed_by: null,
    closed_at: null,
    form: { applicant_ref: "ALEX-1", driver_age: 34, annual_miles: null },
    filled_from_note: [],
    broker_note: "",
    conflicts: [],
    amendments: [],
    info_needed: [],
    findings: [],
    dropped: [],
    unchecked: [],
    changes: [],
    no_changes_reason: null,
    failure: null,
    reviews: [],
    usage: {
      input_tokens: 100,
      output_tokens: 20,
      requests: 3,
      tool_calls: 1,
      seconds: 2.5,
    },
    model: "test-model",
    prompt_version: "1",
    trace_id: null,
    ai_summary: null,
    ...changes,
  };
}
