import {
  callBackend,
  fromAnotherSite,
  readToken,
  refuse,
} from "@/lib/server/session";

type Context = { params: Promise<{ path: string[] }> };

// Nothing that could climb out of /api, encoded or not.
const UNSAFE = /^\.{0,2}$|[/\\%]/;

async function forward(
  request: Request,
  { params }: Context,
): Promise<Response> {
  const token = readToken(request);
  if (!token) return refuse(401, "Not signed in.");
  if (request.method !== "GET" && fromAnotherSite(request)) {
    return refuse(403, "Refused.");
  }
  const { path } = await params;
  if (path.some((segment) => UNSAFE.test(segment))) {
    return refuse(400, "Bad path.");
  }

  const target = `/api/${path.map(encodeURIComponent).join("/")}${new URL(request.url).search}`;
  const reply = await callBackend(target, token, {
    method: request.method,
    body: request.method === "GET" ? undefined : await request.text(),
    contentType: request.headers.get("content-type") ?? undefined,
  });
  if (reply === null) {
    return refuse(502, "The QuoteCheck server cannot be reached.");
  }

  const headers = new Headers({ "cache-control": "no-store" });
  for (const name of ["content-type", "content-disposition"]) {
    const value = reply.headers.get(name);
    if (value) headers.set(name, value);
  }
  return new Response(reply.body, { status: reply.status, headers });
}

export { forward as GET, forward as POST };
