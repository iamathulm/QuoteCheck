/** Code for the route handlers only. The token never reaches the browser's scripts. */

const COOKIE = "qc_session";
const EIGHT_HOURS = 60 * 60 * 8;

export function readToken(request: Request): string | null {
  const header = request.headers.get("cookie") ?? "";
  for (const part of header.split(";")) {
    const [name, ...rest] = part.trim().split("=");
    if (name !== COOKIE) continue;
    try {
      return decodeURIComponent(rest.join("=")) || null;
    } catch {
      return null;
    }
  }
  return null;
}

export function sessionCookie(token: string, maxAge = EIGHT_HOURS): string {
  const secure = process.env.NODE_ENV === "production" ? "; Secure" : "";
  return `${COOKIE}=${encodeURIComponent(token)}; Path=/; HttpOnly; SameSite=Strict; Max-Age=${maxAge}${secure}`;
}

/** Another port on localhost counts as the same site, so SameSite is not enough. */
export function fromAnotherSite(request: Request): boolean {
  const origin = request.headers.get("origin");
  if (!origin) return false;
  try {
    return new URL(origin).host !== request.headers.get("host");
  } catch {
    return true;
  }
}

export function refuse(status: number, detail: string): Response {
  return Response.json({ detail }, { status });
}

/** ``null`` when the backend cannot be reached. */
export async function callBackend(
  path: string,
  token: string,
  init: { method?: string; body?: string; contentType?: string } = {},
): Promise<Response | null> {
  const base = (process.env.BACKEND_URL ?? "http://localhost:8000").replace(
    /\/$/,
    "",
  );
  const headers: Record<string, string> = { authorization: `Bearer ${token}` };
  if (init.contentType) headers["content-type"] = init.contentType;
  try {
    return await fetch(`${base}${path}`, {
      method: init.method ?? "GET",
      body: init.body,
      headers,
      cache: "no-store",
      redirect: "manual",
    });
  } catch {
    return null;
  }
}
