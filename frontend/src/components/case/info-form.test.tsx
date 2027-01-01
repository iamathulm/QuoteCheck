import { afterEach, expect, mock, test } from "bun:test";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";

import { json, restoreFetch, stubFetch } from "../../../test/fetch";
import { InfoForm } from "./info-form";

afterEach(cleanup);
restoreFetch();

const send = () => screen.getByRole("button", { name: "Send answers" });

test("only the fields asked for are shown", () => {
  render(
    <InfoForm
      id="abc"
      fields={["annual_miles"]}
      note="How far do they drive?"
      onSent={() => {}}
    />,
  );

  expect(screen.getByLabelText("Miles a year")).toBeTruthy();
  expect(screen.queryByLabelText("Driver's age")).toBeNull();
  expect(screen.getByText(/How far do they drive/)).toBeTruthy();
});

test("sends what was filled in and leaves blanks out", async () => {
  const fetch = stubFetch(() => json({}, 202));
  const sent = mock(() => {});
  render(
    <InfoForm id="abc" fields={["annual_miles", "driver_age"]} onSent={sent} />,
  );
  expect(send()).toHaveProperty("disabled", true);

  fireEvent.change(screen.getByLabelText("Miles a year"), {
    target: { value: "0" },
  });
  fireEvent.click(send());

  await waitFor(() => expect(sent).toHaveBeenCalled());
  expect(JSON.parse(String(fetch.mock.calls[0][1]?.body))).toEqual({
    fields: { annual_miles: 0 },
  });
});
