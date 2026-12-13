import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { accessCookie, refreshCookie, saveSession, withSession } from "../../auth/session";
import { isApiUnavailable, unavailableMessage } from "./failure";
import { sendApi } from "./api";

/** Runs a workspace mutation with one retry after an expired access token. */
export async function mutate(path: string, init: RequestInit, timeoutMs?: number) {
  const jar = await cookies();
  const result = await withSession(jar.get(accessCookie)?.value, jar.get(refreshCookie)?.value,
    (token) => sendApi(path, token, init, timeoutMs).catch(() => null));
  if (result.tokens) await saveSession(result.tokens);
  if (result.response?.status === 401) redirect("/login");
  return result.response;
}

/** Returns a safe, human-readable API error. */
export async function errorMessage(response: Response | null) {
  if (isApiUnavailable(response)) return unavailableMessage;
  const body = await response?.json().catch(() => null);
  if (typeof body?.detail === "string") return body.detail;
  if (response?.status === 404) return "This item could not be found. It may have been deleted.";
  return response?.status === 422 ? "Check the submitted fields." : "The request could not be completed.";
}
