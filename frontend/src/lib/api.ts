/** Calls to the backend, all through this app's proxy, which adds the token. */

import type {
  CaseDetail,
  CaseStatus,
  CaseSummary,
  EvalReport,
  FieldValue,
  FormField,
  ReviewAction,
  Submission,
} from "./types";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

type Problem = { loc: (string | number)[]; msg: string };

function explain(status: number, detail: unknown): string {
  if (status === 409) return "Someone else already updated this case";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return (detail as Problem[])
      .map((problem) => `${problem.loc.at(-1)}: ${problem.msg}`)
      .join(". ");
  }
  return "Something went wrong. Try again.";
}

async function request<T>(path: string, body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(
      `/api/backend/${path}`,
      body === undefined
        ? {}
        : {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify(body),
          },
    );
  } catch {
    throw new ApiError(0, "The server cannot be reached.");
  }
  const data = await response.json().catch(() => null);
  if (response.ok) return data as T;
  // The session ended, for example because the token was changed.
  // A full load, so nothing from the old session stays on screen.
  // eslint-disable-next-line @next/next/no-location-assign-relative-destination
  if (response.status === 401) window.location.assign("/login");
  throw new ApiError(response.status, explain(response.status, data?.detail));
}

const caseUrl = (id: string) => `cases/${encodeURIComponent(id)}`;

export function submitCase(submission: Submission) {
  return request<{ id: string }>("cases", submission);
}

export function listCases(status?: CaseStatus) {
  return request<CaseSummary[]>(status ? `cases?status=${status}` : "cases");
}

export function getCase(id: string) {
  return request<CaseDetail>(caseUrl(id));
}

export function supplyInfo(
  id: string,
  fields: Partial<Record<FormField, FieldValue>>,
) {
  return request<unknown>(`${caseUrl(id)}/info`, { fields });
}

export function reviewCase(
  id: string,
  review: {
    action: ReviewAction;
    note: string;
    fields: FormField[];
    version: number;
  },
) {
  return request<unknown>(`${caseUrl(id)}/review`, review);
}

export function getEvals() {
  return request<EvalReport>("evals/latest");
}
