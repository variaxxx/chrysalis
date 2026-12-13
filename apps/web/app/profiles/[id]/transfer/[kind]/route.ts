import { unavailablePage } from "../../../../../features/shared/api/unavailable-response";
import { isApiUnavailable, unavailableMessage } from "../../../../../features/shared/api/failure";
import { NextResponse, type NextRequest } from "next/server";
import { accessCookie, authRequest, refreshCookie, withSession, writeSession } from "../../../../../features/auth/session";
import { profileHref, profilePageNumber } from "../../../../../features/profiles/profile-links";

type Context = { params: Promise<{ id: string; kind: string }> };
const maxCookieBytes = 16 * 1024 ** 2;

/** Builds a profile API URL for an allowlisted transfer. */
function transferUrl(id: string, operation: "cookies" | "export") {
  const base = process.env.CHRYSALIS_API_URL ?? "http://127.0.0.1:8000";
  return new URL(`/api/profiles/${encodeURIComponent(id)}/${operation}`, base);
}

/** Streams profile downloads to the browser and sends download failures back to Data. */
export async function GET(request: NextRequest, { params }: Context) {
  const { id, kind } = await params;
  if (kind !== "zip" && kind !== "cookies") return NextResponse.json({ detail: "Download not found." }, { status: 404 });

  const url = transferUrl(id, kind === "zip" ? "export" : "cookies");
  if (kind === "cookies") {
    for (const value of request.nextUrl.searchParams.getAll("domain")) {
      for (const domain of value.split(/[\s,]+/).filter(Boolean)) url.searchParams.append("domain", domain);
    }
  }

  const { response, tokens } = await withSession(
    request.cookies.get(accessCookie)?.value,
    request.cookies.get(refreshCookie)?.value,
    (token) => fetch(url, {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
      cache: "no-store",
      redirect: "error",
      signal: request.signal,
    }).catch(() => null),
  );

  let outgoing: NextResponse;
  if (response?.ok && response.body) {
    const headers = new Headers({ "Cache-Control": "no-store" });
    headers.set("Content-Type", response.headers.get("Content-Type") ?? "application/octet-stream");
    headers.set("Content-Disposition", response.headers.get("Content-Disposition") ??
      (kind === "zip" ? 'attachment; filename="profile.zip"' : 'attachment; filename="cookies.json"'));
    const length = response.headers.get("Content-Length");
    if (length && !response.headers.has("Content-Encoding")) headers.set("Content-Length", length);
    outgoing = new NextResponse(response.body, { headers });
  } else if (isApiUnavailable(response)) {
    await response?.body?.cancel();
    outgoing = await unavailablePage(request.method === "HEAD");
  } else {
    await response?.body?.cancel();
    const page = profilePageNumber(request.nextUrl.searchParams.get("page") ?? undefined);
    const destination = new URL(response?.status === 401 ? "/login" : profileHref(page, id, undefined, "data"), request.url);
    if (response?.status !== 401) {
      destination.searchParams.set("transferError", response?.status === 409 ? "busy" : response?.status === 507 ? "storage-full" : "download");
    }
    outgoing = NextResponse.redirect(destination, 303);
    outgoing.headers.set("Cache-Control", "no-store");
  }
  if (tokens) writeSession(outgoing.cookies, tokens);
  return outgoing;
}

/** Passes a cookie bundle to the API without exposing its contents in the UI. */
export async function POST(request: NextRequest, { params }: Context) {
  const { id, kind } = await params;
  if (kind !== "cookies") return new NextResponse(null, { status: 405 });
  if (request.headers.get("origin") !== request.nextUrl.origin) {
    return NextResponse.json({ detail: "Invalid request origin." }, { status: 403 });
  }
  if (!request.body || request.headers.get("Content-Type") !== "application/json") {
    return NextResponse.json({ detail: "Choose a JSON file." }, { status: 415 });
  }
  if (Number(request.headers.get("Content-Length")) > maxCookieBytes) {
    return NextResponse.json({ detail: "The cookie file exceeds 16 MiB." }, { status: 413 });
  }

  let access = request.cookies.get(accessCookie)?.value;
  const { response, tokens } = await withSession(access, request.cookies.get(refreshCookie)?.value, (token) => {
    access = token;
    return authRequest("session", { headers: token ? { Authorization: `Bearer ${token}` } : undefined });
  });

  if (!response?.ok) {
    const unavailable = isApiUnavailable(response);
    return NextResponse.json({ detail: unavailable ? unavailableMessage : "Could not authenticate the import." }, {
      status: unavailable ? 503 : response?.status,
      headers: { "Cache-Control": "no-store" },
    });
  }

  const init: RequestInit & { duplex: "half" } = {
    method: "POST",
    headers: { Authorization: `Bearer ${access}`, "Content-Type": "application/json" },
    body: request.body,
    duplex: "half",
    signal: request.signal,
    redirect: "error",
  };
  const upload = await fetch(transferUrl(id, "cookies"), init).catch(() => null);
  const outgoing = upload
    ? new NextResponse(upload.body, { status: upload.status, headers: { "Content-Type": "application/json" } })
    : NextResponse.json({ detail: unavailableMessage }, { status: 503 });
  outgoing.headers.set("Cache-Control", "no-store");
  if (tokens) writeSession(outgoing.cookies, tokens);
  return outgoing;
}
