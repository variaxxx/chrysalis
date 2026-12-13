import { cookies } from "next/headers";
import { notFound, redirect } from "next/navigation";
import { accessCookie } from "../auth/session";

/** Sends an authenticated request to a workspace endpoint. */
export function sendApi(path: string, token: string | undefined, init?: RequestInit) {
  const base = process.env.CHRYSALIS_API_URL ?? "http://127.0.0.1:8000";
  const headers = new Headers(init?.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  return fetch(new URL(`/api${path}`, base), {
    ...init,
    headers,
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(12000),
  });
}

/** Reads authenticated API data on the server. */
export async function readApi<T>(path: string): Promise<T> {
  const response = await sendApi(path, (await cookies()).get(accessCookie)?.value);
  if (response.status === 401) redirect("/login");
  if (response.status === 404) notFound();
  if (!response.ok) throw new Error("Could not load browser manager data");
  return response.json();
}
