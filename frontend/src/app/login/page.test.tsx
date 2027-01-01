import { afterEach, expect, test } from "bun:test";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";

import { json, restoreFetch, stubFetch } from "../../../test/fetch";
import { navigation } from "../../../test/navigation";
import LoginPage from "./page";

afterEach(() => {
  cleanup();
  navigation.push.mockClear();
});
restoreFetch();

function signIn(token: string) {
  fireEvent.change(screen.getByLabelText("Access token"), {
    target: { value: token },
  });
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
}

test("an accepted token opens the cases", async () => {
  const fetch = stubFetch(() => json({ name: "Asha", role: "broker" }));
  render(<LoginPage />);

  signIn("broker-token-0123456789");

  await waitFor(() => expect(navigation.push).toHaveBeenCalledWith("/cases"));
  expect(fetch.mock.calls[0][0]).toBe("/api/session");
});

test("a refused token shows why and stays on the page", async () => {
  stubFetch(() => json({ detail: "That token was not accepted." }, 401));
  render(<LoginPage />);

  signIn("nope");

  expect((await screen.findByRole("alert")).textContent).toContain(
    "not accepted",
  );
  expect(navigation.push).not.toHaveBeenCalled();
});
