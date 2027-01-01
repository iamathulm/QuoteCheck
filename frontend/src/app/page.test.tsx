import { afterEach, expect, test } from "bun:test";
import { cleanup, render, screen } from "@testing-library/react";

import Home from "./page";

afterEach(cleanup);

test("the home page shows the product name as its heading", () => {
  render(<Home />);

  expect(screen.getByRole("heading", { level: 1 }).textContent).toContain(
    "QuoteCheck",
  );
});

test("the home page links to every part of the app", () => {
  render(<Home />);

  const links = screen
    .getAllByRole("link")
    .map((link) => link.getAttribute("href"));

  for (const href of ["/new-quote", "/cases", "/review", "/evals"]) {
    expect(links).toContain(href);
  }
});

test("nothing from the old project is left on the home page", () => {
  const { container } = render(<Home />);

  for (const gone of ["CatBoost", "LangGraph", "Team 23", "conversion"]) {
    expect(container.textContent?.toLowerCase()).not.toContain(
      gone.toLowerCase(),
    );
  }
});
