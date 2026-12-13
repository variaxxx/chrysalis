import { accessCookie, authRequest, refreshCookie, withSession, writeSession } from "../../../features/auth/session";
import { NextResponse, type NextRequest } from "next/server";

/** Streams an authenticated ZIP upload to the profile import endpoint. */
export async function POST(request: NextRequest) {
  if (request.headers.get("origin") !== request.nextUrl.origin) {
    return NextResponse.json({ detail: "Invalid request origin." }, { status: 403 });
  }
  if (!request.body || request.headers.get("content-type") !== "application/zip") {
    return NextResponse.json({ detail: "Choose a ZIP archive." }, { status: 415 });
  }

  let access = request.cookies.get(accessCookie)?.value;
  const { response, tokens } = await withSession(access, request.cookies.get(refreshCookie)?.value, (token) => {
    access = token;
    return authRequest("session", { headers: token ? { Authorization: `Bearer ${token}` } : undefined });
  });

  if (!response?.ok) {
    return NextResponse.json({ detail: "Could not authenticate the upload." }, { status: response?.status ?? 503 });
  }

  const base = process.env.CHRYSALIS_API_URL ?? "http://127.0.0.1:8000";
  const url = new URL("/api/profiles/import", base);
  const name = request.nextUrl.searchParams.get("name");
  if (name) url.searchParams.set("name", name);
  const init: RequestInit & { duplex: "half" } = {
    method: "POST",
    body: request.body,
    duplex: "half",
    headers: { Authorization: `Bearer ${access}`, "Content-Type": "application/zip" },
    redirect: "error",
    signal: request.signal,
  };
  const upload = await fetch(url, init).catch(() => null);
  const outgoing = upload
    ? new NextResponse(upload.body, { status: upload.status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } })
    : NextResponse.json({ detail: "Could not upload the archive." }, { status: 502 });
  if (tokens) writeSession(outgoing.cookies, tokens);
  return outgoing;
}
