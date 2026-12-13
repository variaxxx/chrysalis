import { readApi } from "../shared/api/api";

type BrowserStatusResponse = {
  status: string;
  session: { id: string; end_reason: string | null } | null;
  stream_url: string | null;
  connection_url: string | null;
};

/** Reads the live state and stream metadata for a browser profile. */
export function readBrowserStatus(id: string) {
  return readApi<BrowserStatusResponse>(`/profiles/${encodeURIComponent(id)}/browser`);
}
