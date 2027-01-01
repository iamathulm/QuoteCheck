import { afterEach, expect, test } from "bun:test";
import { cleanup, render, screen } from "@testing-library/react";

import { json, restoreFetch, stubFetch } from "../../../../test/fetch";
import type { ArmReport, EvalReport, Rate } from "@/lib/types";
import EvalsPage from "./page";

afterEach(cleanup);
restoreFetch();

const rate = (successes: number, total: number): Rate => ({
  successes,
  total,
  rate: successes / total,
  low: 0.01,
  high: 0.22,
});

const arm = (falseApprovals: number): ArmReport => ({
  false_approvals: rate(falseApprovals, 22),
  correct_decisions: rate(27, 30),
  correct_rules: rate(23, 30),
  correct_facts: rate(27, 30),
  findings_found: rate(6, 8),
  expected_tools: rate(6, 8),
  failures: rate(1, 30),
  requests: 136,
  input_tokens: 131006,
  output_tokens: 29953,
  cost_usd: 0.0645,
  seconds_median: 3.2,
});

const report = (changes: Partial<EvalReport> = {}): EvalReport => ({
  status: "COMPLETE",
  split: "heldout",
  model: "test-model",
  prompt_version: "1",
  created_at: "2027-01-01T10:00:00Z",
  runs_done: 60,
  runs_planned: 60,
  arms: { workflow: arm(1), single: arm(2) },
  cases: [{ case_id: "a" }, { case_id: "b" }],
  limitations: ["The samples are small."],
  ...changes,
});

test("puts false approvals first, both arms with their intervals", async () => {
  stubFetch(() => json(report()));
  render(<EvalsPage />);

  const rows = await screen.findAllByRole("row");

  expect(rows[1].textContent).toContain("False approvals");
  expect(rows[1].textContent).toContain("1 of 22 (5%)95%: 1–22%");
  expect(rows[1].textContent).toContain("2 of 22 (9%)95%: 1–22%");
  expect(screen.getByText(/2 cases/)).toBeTruthy();
  expect(screen.getByText(/made up/)).toBeTruthy();
  expect(screen.getByText("The samples are small.")).toBeTruthy();
  expect(screen.queryByText(/Incomplete/)).toBeNull();
});

test("an unfinished report says it is incomplete", async () => {
  stubFetch(() => json(report({ status: "INCOMPLETE", runs_done: 41 })));
  render(<EvalsPage />);

  expect(
    await screen.findByText("Incomplete: 41 of 60 runs are done."),
  ).toBeTruthy();
});

test("says so when there is no report", async () => {
  stubFetch(() => json({ detail: "No eval report yet" }, 404));
  render(<EvalsPage />);

  expect((await screen.findByRole("alert")).textContent).toBe(
    "No eval report yet",
  );
});
