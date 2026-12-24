import type { NextRequest } from "next/server";
import { forwardUpload } from "../../../features/shared/api/upload";

/** Streams an authenticated profile archive. */
export function POST(request: NextRequest) {
  const query = new URLSearchParams();
  const name = request.nextUrl.searchParams.get("name");
  if (name) query.set("name", name);
  return forwardUpload(request, `/api/profiles/import?${query}`, "application/zip");
}
