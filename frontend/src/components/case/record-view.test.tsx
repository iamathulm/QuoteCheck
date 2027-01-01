import { afterEach, expect, test } from "bun:test";
import { cleanup, render, screen, within } from "@testing-library/react";

import { decisionRecord } from "../../../test/case";
import type { CheckedFinding } from "@/lib/types";
import { RecordView } from "./record-view";

afterEach(cleanup);

const section = (name: string) => screen.getByRole("region", { name });

const finding = (claim: string, verdict: "supported" | "not_supported") =>
  ({
    finding: {
      id: claim,
      claim,
      severity: "material",
      evidence: [{ source: "note", ref: "note", quote: "delivers parcels" }],
    },
    verdict: { finding_id: claim, verdict, reason: "The note says so." },
    origin: "investigator",
  }) satisfies CheckedFinding;

test("HTML inside the note shows as text", () => {
  const note = '<img src="x" onerror="alert(1)"> <b>bold</b>';
  const { container } = render(
    <RecordView record={decisionRecord({ broker_note: note })} />,
  );

  expect(screen.getByText(note)).toBeTruthy();
  expect(container.querySelector("img, b")).toBeNull();
});

test("says why no change would have led to approval", () => {
  const reason = "It was referred because of what was found.";
  render(<RecordView record={decisionRecord({ no_changes_reason: reason })} />);

  expect(section("What would change this").textContent).toContain(reason);
});

test("lists the changes that would have led to approval", () => {
  render(
    <RecordView
      record={decisionRecord({
        changes: [[{ field: "annual_miles", current: 40000, needed: 35000 }]],
      })}
    />,
  );

  expect(section("What would change this").textContent).toContain(
    "Miles a year from 40000 to 35000",
  );
});

test("keeps rejected findings apart from the ones that count", () => {
  render(
    <RecordView
      record={decisionRecord({
        findings: [finding("Used for deliveries", "supported")],
        dropped: [finding("Lives far away", "not_supported")],
      })}
    />,
  );

  const counted = within(section("Findings"));
  expect(counted.getByText("Used for deliveries")).toBeTruthy();
  expect(counted.queryByText("Lives far away")).toBeNull();
  expect(
    within(section("Dropped findings")).getByText("Lives far away"),
  ).toBeTruthy();
});

test("labels the model's summary and offers the Markdown file", () => {
  render(
    <RecordView record={decisionRecord({ ai_summary: "Looks risky." })} />,
  );

  expect(
    section("AI-written summary (not the reason for the decision)").textContent,
  ).toContain("Looks risky.");
  expect(
    screen.getByRole("link", { name: "Download as Markdown" }),
  ).toHaveProperty(
    "href",
    "http://localhost:3000/api/backend/cases/abc/record.md",
  );
});
