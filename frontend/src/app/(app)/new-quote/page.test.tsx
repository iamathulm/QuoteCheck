import { afterEach, expect, test } from "bun:test";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";

import { json, restoreFetch, stubFetch } from "../../../../test/fetch";
import { navigation } from "../../../../test/navigation";
import NewQuotePage from "./page";

afterEach(() => {
  cleanup();
  navigation.push.mockClear();
});
restoreFetch();

function type(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

const send = () =>
  fireEvent.click(screen.getByRole("button", { name: "Check this quote" }));

test("a blank field is sent as null and a zero as zero", async () => {
  const fetch = stubFetch(() => json({ id: "abc" }, 202));
  render(<NewQuotePage />);

  type("Applicant reference", "ALEX-1");
  type("Accidents in 3 years", "0");
  send();

  await waitFor(() =>
    expect(navigation.push).toHaveBeenCalledWith("/cases/abc"),
  );
  const body = JSON.parse(String(fetch.mock.calls[0][1]?.body));
  expect(body.form.annual_miles).toBeNull();
  expect(body.form.vehicle_use).toBeNull();
  expect(body.form.accidents_3y).toBe(0);
});

test("the note's length is counted", () => {
  render(<NewQuotePage />);

  type("Broker's note", "hello");

  expect(screen.getByText("5 / 4000")).toBeTruthy();
});

test("an example fills the form", () => {
  render(<NewQuotePage />);

  fireEvent.click(screen.getByRole("button", { name: "Missing miles" }));

  const miles = screen.getByLabelText("Miles a year") as HTMLInputElement;
  const age = screen.getByLabelText("Driver's age") as HTMLInputElement;
  expect([miles.value, age.value]).toEqual(["", "34"]);
});

test("a refusal from the server is shown", async () => {
  stubFetch(() =>
    json(
      {
        detail: [{ loc: ["body", "form", "driver_age"], msg: "too young" }],
      },
      422,
    ),
  );
  render(<NewQuotePage />);

  type("Applicant reference", "ALEX-1");
  send();

  expect((await screen.findByRole("alert")).textContent).toBe(
    "driver_age: too young",
  );
});
