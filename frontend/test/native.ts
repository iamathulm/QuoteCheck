import { afterAll, beforeAll } from "bun:test";

export const native = {} as {
  Request: typeof Request;
  Response: typeof Response;
  Headers: typeof Headers;
};

/** Use the server's own Request and Response for the tests in one file. */
export function withServerGlobals() {
  const browser = {} as typeof native;
  beforeAll(() => {
    Object.assign(browser, { Request, Response, Headers });
    Object.assign(globalThis, native);
  });
  afterAll(() => {
    Object.assign(globalThis, browser);
  });
}
