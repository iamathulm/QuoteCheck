import { afterEach, expect, test } from "bun:test";
import { cleanup, render, screen, waitFor } from "@testing-library/react";

import { caseDetail } from "../../../test/case";
import { json, restoreFetch, stubFetch } from "../../../test/fetch";
import { CaseView } from "./case-view";

afterEach(cleanup);
restoreFetch();

const stage = (name: string) =>
  screen.getByRole("listitem", { name: new RegExp(name) }).textContent;

test("polling stops once the case is waiting for a person", async () => {
  const replies = [caseDetail(), caseDetail({ status: "AWAITING_REVIEW" })];
  const fetch = stubFetch(() => json(replies.shift() ?? replies[0]));
  render(<CaseView id="abc" pollMs={5} />);

  await screen.findByText("Needs review");
  await new Promise((resolve) => setTimeout(resolve, 60));

  expect(fetch).toHaveBeenCalledTimes(2);
});

test("a running case shows which step is going", async () => {
  stubFetch(() =>
    json(caseDetail({ extraction: { contains_instructions: false } })),
  );
  render(<CaseView id="abc" pollMs={10_000} />);

  await screen.findByText("Running");

  expect(stage("Intake")).toContain("done");
  expect(stage("Investigator")).toContain("running");
  expect(stage("Critic")).toContain("waiting");
});

test("a failed step shows its reason and the steps after it are skipped", async () => {
  stubFetch(() =>
    json(
      caseDetail({
        status: "AWAITING_REVIEW",
        extraction: { contains_instructions: false },
        decision: { outcome: "REFER", risk: null },
        failure: "investigator: the model did not give a usable answer",
      }),
    ),
  );
  render(<CaseView id="abc" />);

  await waitFor(() => expect(stage("Investigator")).toContain("failed"));

  expect(stage("Investigator")).toContain(
    "the model did not give a usable answer",
  );
  expect(stage("Critic")).toContain("skipped");
  expect(stage("Rules")).toContain("done");
});

test("a case that does not exist says so", async () => {
  stubFetch(() => json({ detail: "No such case" }, 404));
  render(<CaseView id="nope" />);

  expect((await screen.findByRole("alert")).textContent).toBe("No such case");
});
