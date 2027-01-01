import {
  callBackend,
  fromAnotherSite,
  readToken,
  refuse,
  sessionCookie,
} from "@/lib/server/session";

// Printable, no spaces: anything else cannot go in a request header.
const TOKEN = /^[\x21-\x7e]{1,512}$/;
const UNREACHABLE = "The QuoteCheck server cannot be reached.";

async function whoAmI(token: string): Promise<Response> {
  const reply = await callBackend("/api/me", token);
  if (reply === null) return refuse(502, UNREACHABLE);
  if (!reply.ok) return refuse(401, "That token was not accepted.");
  const { name, role } = await reply.json();
  return Response.json({ name, role });
}

export async function GET(request: Request): Promise<Response> {
  const token = readToken(request);
  return token ? whoAmI(token) : refuse(401, "Not signed in.");
}

export async function POST(request: Request): Promise<Response> {
  if (fromAnotherSite(request)) return refuse(403, "Refused.");
  const body = await request.json().catch(() => null);
  const token: unknown = body?.token;
  if (typeof token !== "string" || !TOKEN.test(token)) {
    return refuse(401, "That token was not accepted.");
  }
  const response = await whoAmI(token);
  if (response.ok) response.headers.set("set-cookie", sessionCookie(token));
  return response;
}

export async function DELETE(request: Request): Promise<Response> {
  if (fromAnotherSite(request)) return refuse(403, "Refused.");
  return new Response(null, {
    status: 204,
    headers: { "set-cookie": sessionCookie("", 0) },
  });
}
