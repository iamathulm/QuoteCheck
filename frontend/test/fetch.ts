import { afterEach, mock } from "bun:test";

type Handler = (url: string, init: RequestInit) => Response | Promise<Response>;

const original = globalThis.fetch;

/** Replace fetch for one test. Returns the spy, to check what was sent. */
export function stubFetch(handler: Handler) {
  const spy = mock(async (input: unknown, init: RequestInit = {}) =>
    handler(String(input), init),
  );
  globalThis.fetch = spy as unknown as typeof fetch;
  return spy;
}

export function json(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json" },
  });
}

export function restoreFetch() {
  afterEach(() => {
    globalThis.fetch = original;
  });
}
