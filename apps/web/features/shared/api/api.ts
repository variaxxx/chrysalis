import { cookies } from "next/headers";
import { notFound, redirect } from "next/navigation";
import { accessCookie } from "../../auth/session";
import { isApiUnavailable, unavailableMessage } from "./failure";

/** Sends an authenticated request to a workspace endpoint. */
export function sendApi(path: string, token: string | undefined, init?: RequestInit, timeoutMs = 12000) {
  const base = process.env.CHRYSALIS_API_URL ?? "http://127.0.0.1:8000";
  const headers = new Headers(init?.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  return fetch(new URL(`/api${path}`, base), {
    ...init,
    headers,
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(timeoutMs),
  });
}

/** Reads API data and lets callers handle a missing record. */
export async function findApi<T>(path: string): Promise<T | null> {
  const token = (await cookies()).get(accessCookie)?.value;
  const response = await sendApi(path, token).catch(() => null);
  if (!response || isApiUnavailable(response)) throw new Error(unavailableMessage);
  if (response.status === 401) redirect("/login");
  if (response.status === 404) return null;
  if (!response.ok) throw new Error("Could not load browser manager data");
  return response.json();
}

/** Reads authenticated API data and renders the not-found page for missing records. */
export async function readApi<T>(path: string): Promise<T> {
  const value = await findApi<T>(path);
  if (value === null) notFound();
  return value;
}
