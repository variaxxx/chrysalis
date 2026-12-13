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
  const outgoing = response?.ok
    ? NextResponse.next({ request: { headers: request.headers } })
    : new NextResponse(null, { status: 503, headers: { "Cache-Control": "no-store" } });
  if (tokens) writeSession(outgoing.cookies, tokens);
  return outgoing;
}

export const config = { matcher: ["/profiles/:path*", "/proxies/:path*"] };
