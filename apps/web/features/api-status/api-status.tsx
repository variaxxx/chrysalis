import { ApiStatusChip } from "./api-status-chip";

/** Displays the result of the backend health request. */
export async function ApiStatus() {
  const apiUrl = process.env.CHRYSALIS_API_URL ?? "http://127.0.0.1:8000";
  const response = await fetch(new URL("/health", apiUrl), {
    cache: "no-store",
    signal: AbortSignal.timeout(2000),
  }).catch(() => null);

  return <ApiStatusChip available={response?.ok ?? false} />;
}
