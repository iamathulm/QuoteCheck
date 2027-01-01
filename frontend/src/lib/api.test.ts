import { expect, test } from "bun:test";

import { json, restoreFetch, stubFetch } from "../../test/fetch";
import { ApiError, listCases, reviewCase, submitCase } from "./api";

restoreFetch();

async function failure(call: Promise<unknown>): Promise<ApiError> {
  try {
    await call;
  } catch (error) {
    return error as ApiError;
  }
  throw new Error("the call did not fail");
}

test("a conflict says someone else got there first", async () => {
  stubFetch(() => json({ detail: "The case has changed." }, 409));

  const error = await failure(
    reviewCase("a", { action: "approve", note: "", fields: [], version: 3 }),
  );

  expect(error.status).toBe(409);
  expect(error.message).toBe("Someone else already updated this case");
});

test("a rejected field is named", async () => {
  stubFetch(() =>
    json(
      {
        detail: [
          {
            loc: ["body", "form", "driver_age"],
            msg: "Input should be at least 16",
          },
        ],
      },
      422,
    ),
  );

  const error = await failure(
    submitCase({ form: { applicant_ref: "A" }, broker_note: "" }),
  );

  expect(error.message).toBe("driver_age: Input should be at least 16");
});

test("the list is filtered by status through the proxy", async () => {
  const fetch = stubFetch(() => json([]));

  await listCases("AWAITING_INFO");

  expect(fetch.mock.calls[0][0]).toBe(
    "/api/backend/cases?status=AWAITING_INFO",
  );
});
