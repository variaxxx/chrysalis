import { NextResponse, type NextRequest } from "next/server";
import { accessCookie, refreshCookie, withSession, writeSession } from "../../../../../features/auth/session";
import type { ViewerConnection } from "../../../../../features/viewer/connection";
import { sendApi } from "../../../../../features/shared/api/api";

type BrowserConnectionResponse = { session: { id: string } | null; status: string; stream_url: string | null; connection_url: string | null };

/** Issues fresh stream metadata to the viewer through the authenticated web session. */
export async function GET(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { response, tokens } = await withSession(
    request.cookies.get(accessCookie)?.value,
    request.cookies.get(refreshCookie)?.value,
    (token) => sendApi(`/profiles/${encodeURIComponent(id)}/browser`, token).catch(() => null),
  );
  const headers = { "Cache-Control": "no-store" };
  if (!response?.ok) {
    const outgoing = NextResponse.json(null, { status: response?.status ?? 503, headers });
    if (tokens) writeSession(outgoing.cookies, tokens);
    return outgoing;
  }

  const browser: BrowserConnectionResponse = await response.json();
  const connection: ViewerConnection = {
    status: browser.status,
    sessionId: browser.session?.id,
    hasStream: Boolean(browser.stream_url),
    connectionUrl: browser.connection_url,
  };
  const outgoing = NextResponse.json(connection, { headers });
  if (tokens) writeSession(outgoing.cookies, tokens);
  return outgoing;
}
