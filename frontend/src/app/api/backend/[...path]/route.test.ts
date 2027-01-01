import { describe, expect, test } from "bun:test";

import { json, restoreFetch, stubFetch } from "../../../../../test/fetch";
import { withServerGlobals } from "../../../../../test/native";
import { GET, POST } from "./route";

withServerGlobals();
restoreFetch();

const TOKEN = "broker-token-0123456789";

function call(
  path: string[],
  headers: Record<string, string> = { cookie: `qc_session=${TOKEN}` },
  init: RequestInit = {},
  query = "",
) {
  const request = new Request(
    `http://localhost:3000/api/backend/${path.join("/")}${query}`,
    { ...init, headers: { host: "localhost:3000", ...headers } },
  );
  const handler = init.method === "POST" ? POST : GET;
  return handler(request, { params: Promise.resolve({ path }) });
}

describe("the API proxy", () => {
  test("refuses a request with no session without calling the backend", async () => {
    const backend = stubFetch(() => json({}));

    const response = await call(["cases"], {});

    expect(response.status).toBe(401);
    expect(backend).not.toHaveBeenCalled();
  });

  test("forwards the path and query with the token from the cookie", async () => {
    const backend = stubFetch(() => json([{ id: "a" }]));

    const response = await call(["cases"], undefined, {}, "?status=APPROVED");

    const [url, init] = backend.mock.calls[0];
    expect(url).toBe("http://localhost:8000/api/cases?status=APPROVED");
    expect(new Headers(init?.headers).get("authorization")).toBe(
      `Bearer ${TOKEN}`,
    );
    expect(await response.json()).toEqual([{ id: "a" }]);
  });

  test.each([[".."], ["."], ["a/b"], ["%2e%2e"], [""]])(
    "rejects the path segment %p",
    async (segment) => {
      const backend = stubFetch(() => json({}));

      const response = await call(["cases", segment]);

      expect(response.status).toBe(400);
      expect(backend).not.toHaveBeenCalled();
    },
  );

  test("refuses a write sent by another site", async () => {
    const backend = stubFetch(() => json({}));

    const response = await call(
      ["cases"],
      { cookie: `qc_session=${TOKEN}`, origin: "http://localhost:4000" },
      { method: "POST", body: "{}" },
    );

    expect(response.status).toBe(403);
    expect(backend).not.toHaveBeenCalled();
  });

  test("keeps the backend's status and drops its cookies", async () => {
    stubFetch(
      () =>
        new Response('{"detail":"changed"}', {
          status: 409,
          headers: { "set-cookie": "x=1", "content-type": "application/json" },
        }),
    );

    const response = await call(["cases", "a", "review"], undefined, {
      method: "POST",
      body: "{}",
    });

    expect(response.status).toBe(409);
    expect(response.headers.get("set-cookie")).toBeNull();
  });

  test("says so when the backend cannot be reached", async () => {
    stubFetch(() => {
      throw new Error("refused");
    });

    expect((await call(["cases"])).status).toBe(502);
  });
});
