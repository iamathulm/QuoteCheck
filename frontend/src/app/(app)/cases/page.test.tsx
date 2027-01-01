import { afterEach, expect, test } from "bun:test";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";

import { json, restoreFetch, stubFetch } from "../../../../test/fetch";
import CasesPage from "./page";

afterEach(cleanup);
restoreFetch();

const row = {
  id: "abc",
  status: "AWAITING_INFO",
  applicant_ref: "ALEX-1",
  outcome: "REQUEST_INFO",
  created_by: "Asha",
  created_at: "2027-01-01T10:00:00Z",
  updated_at: "2027-01-01T10:00:00Z",
  version: 2,
};

test("each case links to its page", async () => {
  stubFetch(() => json([row]));
  render(<CasesPage />);

  const link = await screen.findByRole("link", { name: "ALEX-1" });

  expect(link.getAttribute("href")).toBe("/cases/abc");
});

test("filtering by status asks the server, and says when there is none", async () => {
  const fetch = stubFetch((url) => json(url.includes("status=") ? [] : [row]));
  render(<CasesPage />);
  await screen.findByRole("link", { name: "ALEX-1" });

  fireEvent.click(screen.getByRole("button", { name: "Declined" }));

  expect(await screen.findByText("No cases to show.")).toBeTruthy();
  expect(fetch.mock.calls.at(-1)?.[0]).toBe(
    "/api/backend/cases?status=DECLINED",
  );
});
