import type { CaseDetail } from "../src/lib/types";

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
