import { afterEach, expect, test } from "bun:test";
import { cleanup, render, screen, waitFor } from "@testing-library/react";

import { json, restoreFetch, stubFetch } from "../../../test/fetch";
import { navigation } from "../../../test/navigation";
import { AppShell } from "./app-shell";

afterEach(() => {
  cleanup();
  navigation.replace.mockClear();
});
restoreFetch();

function shell() {
  return render(
    <AppShell>
      <p>page body</p>
    </AppShell>,
  );
}

test("a broker is not offered the review queue", async () => {
  stubFetch(() => json({ name: "Asha", role: "broker" }));
  shell();

  await screen.findByText("page body");

  expect(screen.queryByRole("link", { name: "Review" })).toBeNull();
  expect(screen.getByRole("link", { name: "Cases" })).toBeTruthy();
});

test("an underwriter is offered the review queue", async () => {
  stubFetch(() => json({ name: "Ben", role: "underwriter" }));
  shell();

  expect(await screen.findByRole("link", { name: "Review" })).toBeTruthy();
});

test("someone not signed in is sent to sign in and sees no page", async () => {
  stubFetch(() => json({ detail: "Not signed in." }, 401));
  shell();

  await waitFor(() =>
    expect(navigation.replace).toHaveBeenCalledWith("/login"),
  );
  expect(screen.queryByText("page body")).toBeNull();
});
