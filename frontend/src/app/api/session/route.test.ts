import { describe, expect, test } from "bun:test";

import { json, restoreFetch, stubFetch } from "../../../../test/fetch";
import { withServerGlobals } from "../../../../test/native";
import { DELETE, GET, POST } from "./route";

withServerGlobals();
restoreFetch();

const TOKEN = "broker-token-0123456789";
const HOST = { host: "localhost:3000" };

function signIn(token: unknown) {
  return POST(
    new Request("http://localhost:3000/api/session", {
      method: "POST",
      headers: HOST,
      body: JSON.stringify({ token }),
    }),
  );
}

describe("signing in", () => {
  test("keeps an accepted token in a cookie scripts cannot read", async () => {
    stubFetch(() => json({ name: "Asha", role: "broker" }));

    const response = await signIn(TOKEN);
    const cookie = response.headers.get("set-cookie") ?? "";

    expect(response.status).toBe(200);
    expect(cookie).toContain(`qc_session=${TOKEN}`);
    expect(cookie).toContain("HttpOnly");
    expect(cookie).toContain("SameSite=Strict");
    expect(await response.text()).not.toContain(TOKEN);
  });

  test("sets no cookie for a token the backend refuses", async () => {
    stubFetch(() => json({ detail: "no" }, 401));

    const response = await signIn("wrong-token");

    expect(response.status).toBe(401);
    expect(response.headers.get("set-cookie")).toBeNull();
  });

  test.each([[""], ["two words"], ["line\nbreak"], [42]])(
    "refuses %p without calling the backend",
    async (token) => {
      const backend = stubFetch(() => json({}));

      expect((await signIn(token)).status).toBe(401);
      expect(backend).not.toHaveBeenCalled();
    },
  );

  test("says who is signed in, and nothing about the token", async () => {
    stubFetch(() => json({ name: "Ben", role: "underwriter", token: TOKEN }));

    const response = await GET(
      new Request("http://localhost:3000/api/session", {
        headers: { ...HOST, cookie: `qc_session=${TOKEN}` },
      }),
    );

    expect(await response.json()).toEqual({
      name: "Ben",
      role: "underwriter",
    });
  });

  test("signing out clears the cookie", async () => {
    const response = await DELETE(
      new Request("http://localhost:3000/api/session", {
        method: "DELETE",
        headers: HOST,
      }),
    );

    expect(response.headers.get("set-cookie")).toContain("Max-Age=0");
  });
});
