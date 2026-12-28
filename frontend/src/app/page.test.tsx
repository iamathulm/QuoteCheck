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
