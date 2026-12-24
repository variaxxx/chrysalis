import type { NextRequest } from "next/server";
import { forwardUpload } from "../../../../../features/shared/api/upload";

/** Forwards the file to the session selected by the viewer. */
export async function POST(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const query = request.nextUrl.searchParams;
  return forwardUpload(request, `/api/profiles/${encodeURIComponent(id)}/browser/uploads?${query}`, "application/octet-stream");
}
