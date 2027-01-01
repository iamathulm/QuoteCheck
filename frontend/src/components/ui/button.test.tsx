import { afterEach, expect, mock, test } from "bun:test";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";

import { Button } from "./button";

afterEach(cleanup);

test("a button renders its label and responds to a click", () => {
  const clicked = mock(() => {});
  render(<Button onClick={clicked}>Send</Button>);

  fireEvent.click(screen.getByRole("button", { name: "Send" }));

  expect(clicked).toHaveBeenCalledTimes(1);
});
