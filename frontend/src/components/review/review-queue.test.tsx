import { afterEach, expect, test } from "bun:test";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";

import { caseDetail, decisionRecord } from "../../../test/case";
import { json, restoreFetch, stubFetch } from "../../../test/fetch";
import { UserContext } from "../layout/user-context";
import { ReviewQueue } from "./review-queue";

afterEach(cleanup);
restoreFetch();

const row = {
  id: "abc",
  status: "AWAITING_REVIEW",
  applicant_ref: "ALEX-1",
  outcome: "REFER",
  created_by: "Asha",
  created_at: "2027-01-01T10:00:00Z",
  updated_at: "2027-01-01T10:00:00Z",
  version: 4,
};

const waiting = caseDetail({
  status: "AWAITING_REVIEW",
  version: 4,
  record: decisionRecord(),
});

function queue(role: "broker" | "underwriter" = "underwriter") {
  render(
    <UserContext value={{ name: "Ben", role }}>
      <ReviewQueue />
    </UserContext>,
  );
}

const button = (name: string) =>
  screen.getByRole("button", { name }) as HTMLButtonElement;

/** A queue with one case, opened. ``onReview`` answers the review call. */
async function opened(
  onReview: () => Response = () => json({}),
  detail = () => waiting,
) {
  const fetch = stubFetch((url) => {
    if (url.endsWith("/review")) return onReview();
    if (url.includes("status=")) return json([row]);
    return json(detail());
  });
  queue();
  fireEvent.click(await screen.findByRole("button", { name: /ALEX-1/ }));
  await screen.findByRole("button", { name: "Approve" });
  return fetch;
}

const sent = (fetch: Awaited<ReturnType<typeof opened>>) =>
  JSON.parse(
    String(
      fetch.mock.calls.find(([url]) => String(url).endsWith("/review"))?.[1]
        ?.body,
    ),
  );

test("declining needs a note", async () => {
  await opened();
  expect(button("Decline").disabled).toBe(true);

  fireEvent.change(screen.getByLabelText("Note"), {
    target: { value: "Delivery work is not covered." },
  });

  expect(button("Decline").disabled).toBe(false);
});

test("asking for information needs at least one field", async () => {
  const fetch = await opened();
  expect(button("Request information").disabled).toBe(true);

  fireEvent.click(screen.getByRole("checkbox", { name: "Miles a year" }));
  fireEvent.click(button("Request information"));

  await waitFor(() => expect(() => sent(fetch)).not.toThrow());
  expect(sent(fetch)).toEqual({
    action: "request_info",
    note: "",
    fields: ["annual_miles"],
    version: 4,
  });
});

test("a conflict reads the case again and says why", async () => {
  let current = waiting;
  await opened(
    () => {
      current = caseDetail({
        status: "APPROVED",
        version: 5,
        record: decisionRecord({ status: "APPROVED" }),
      });
      return json({ detail: "changed" }, 409);
    },
    () => current,
  );

  fireEvent.click(button("Approve"));

  expect((await screen.findByRole("alert")).textContent).toBe(
    "Someone else already updated this case",
  );
  await screen.findByText("Approved");
  expect(screen.queryByRole("button", { name: "Approve" })).toBeNull();
});

test("a broker is told the queue is not theirs", () => {
  const fetch = stubFetch(() => json([]));
  queue("broker");

  expect(
    screen.getByText("Only an underwriter can review cases."),
  ).toBeTruthy();
  expect(fetch).not.toHaveBeenCalled();
});
