import { unavailableMessage } from "./features/shared/api/failure";
import { unavailablePage } from "./features/shared/api/unavailable-response";
import { NextResponse, type NextRequest } from "next/server";
import {
  accessCookie,
  authRequest,
  refreshCookie,
  withSession,
  writeSession,
} from "./features/auth/session";

/** Checks protected navigation and silently retries unauthorized requests. */
export async function proxy(request: NextRequest) {
  if (request.method !== "GET" && request.method !== "HEAD") {
    return NextResponse.next();
  }

  const access = request.cookies.get(accessCookie)?.value;
  const refresh = request.cookies.get(refreshCookie)?.value;
  if (!access && !refresh) return NextResponse.redirect(new URL("/login", request.url));

  const { response, tokens } = await withSession(access, refresh, (token) =>
    authRequest("session", {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    }),
  );

  if (response?.status === 401) {
    const redirect = NextResponse.redirect(new URL("/login", request.url));
    redirect.cookies.delete(accessCookie);
    redirect.cookies.delete(refreshCookie);
    return redirect;
  }

  if (tokens) {
    request.cookies.set(accessCookie, tokens.access_token);
    request.cookies.set(refreshCookie, tokens.refresh_token);
  }
  if (!response?.ok) {
    if (/^\/profiles\/[^/]+\/browser\/connection\/?$/.test(request.nextUrl.pathname)) {
      const headers = { "Cache-Control": "no-store" };
      const outgoing = request.method === "HEAD"
        ? new NextResponse(null, { status: 503, headers })
        : NextResponse.json({ detail: unavailableMessage }, { status: 503, headers });
      if (tokens) writeSession(outgoing.cookies, tokens);
      return outgoing;
    }
    const outgoing = await unavailablePage(request.method === "HEAD");
    if (tokens) writeSession(outgoing.cookies, tokens);
    return outgoing;
  }

  const outgoing = NextResponse.next({ request: { headers: request.headers } });
  if (tokens) writeSession(outgoing.cookies, tokens);
  return outgoing;
}

export const config = {
  // Upload routes authenticate directly and stream without the proxy body buffer.
  matcher: [
    "/profiles",
    "/profiles/((?!import(?:/|$)|[^/]+/browser/uploads(?:/|$)).*)",
    "/proxies/:path*",
  ],
};
