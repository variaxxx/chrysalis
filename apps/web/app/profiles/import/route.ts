import { isApiUnavailable, unavailableMessage } from "../../../features/shared/api/failure";
import { accessCookie, authRequest, refreshCookie, withSession, writeSession } from "../../../features/auth/session";
import { NextResponse, type NextRequest } from "next/server";

/** Streams an authenticated ZIP upload to the profile import endpoint. */
export async function POST(request: NextRequest) {
  const host = request.headers.get("host");
  const origin = process.env.CHRYSALIS_PUBLIC_ORIGIN || (host && `http://${host}`);
  if (!origin || request.headers.get("origin") !== origin) {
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
    const unavailable = isApiUnavailable(response);
    return NextResponse.json({ detail: unavailable ? unavailableMessage : "Could not authenticate the upload." }, {
      status: unavailable ? 503 : response?.status,
      headers: { "Cache-Control": "no-store" },
    });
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
    : NextResponse.json({ detail: unavailableMessage }, { status: 503 });
  if (tokens) writeSession(outgoing.cookies, tokens);
  return outgoing;
}
