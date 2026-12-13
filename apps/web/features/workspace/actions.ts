"use server";

import { revalidatePath } from "next/cache";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { accessCookie, refreshCookie, saveSession, withSession } from "../auth/session";
import { sendApi } from "./api";
import { isProfileSection, profileHref, profilePageNumber, type ProfileSection } from "./profile-links";
import type { ProxyCheck } from "./models";

/** Runs a workspace mutation with one retry after an expired access token. */
async function mutate(path: string, init: RequestInit) {
  const jar = await cookies();
  const result = await withSession(jar.get(accessCookie)?.value, jar.get(refreshCookie)?.value,
    (token) => sendApi(path, token, init).catch(() => null));
  if (result.tokens) await saveSession(result.tokens);
  if (result.response?.status === 401) redirect("/login");
  return result.response;
}

/** Returns a safe, human-readable API error. */
async function errorMessage(response: Response | null) {
  const body = await response?.json().catch(() => null);
  if (typeof body?.detail === "string") return body.detail;
  return response?.status === 422 ? "Check the submitted fields." : "The request could not be completed.";
}

/** Starts or stops one profile and updates the registry. */
export async function browserAction(id: string, operation: "start" | "stop") {
  if (operation !== "start" && operation !== "stop") return "Invalid browser action.";
  const response = await mutate(`/profiles/${encodeURIComponent(id)}/browser/${operation}`, { method: "POST" });
  if (!response?.ok) return errorMessage(response);
  revalidatePath("/profiles");
  revalidatePath(`/profiles/${encodeURIComponent(id)}`, "layout");
  const result = await response.json();
  return result.status === "failed" ? "The browser failed to start." : null;
}

/** Deletes a record after an explicit confirmation in the interface. */
export async function deleteRecord(section: "profiles" | "proxies", id: string, returnPage?: number) {
  if (section !== "profiles" && section !== "proxies") return "Invalid section.";
  const response = await mutate(`/${section}/${encodeURIComponent(id)}`, { method: "DELETE" });
  if (!response?.ok) return errorMessage(response);
  revalidatePath(`/${section}`);
  if (returnPage !== undefined) {
    redirect(section === "profiles" ? profileHref(profilePageNumber(String(returnPage))) : "/proxies");
  }
  return null;
}

/** Checks one saved proxy without storing the result on the server. */
export async function checkProxy(id: string): Promise<ProxyCheck | string> {
  const response = await mutate(`/proxies/${encodeURIComponent(id)}/check`, { method: "POST" });
  return response?.ok ? response.json() : errorMessage(response);
}

/** Creates or updates a record using the fields for its section. */
export async function saveRecord(
  section: "profiles" | "proxies", id: string | null, listPage: number | undefined, returnToList: boolean, returnSection: ProfileSection, _previous: string | null, form: FormData,
) {
  if (section !== "profiles" && section !== "proxies") return "Invalid section.";
  const value = (key: string) => String(form.get(key) ?? "").trim();
  const name = value("name");
  const fields: Record<string, unknown> = section === "profiles" ? {
    name, os_type: value("os_type"), proxy_id: value("proxy_id") === "none" ? null : value("proxy_id") || null,
    locale: value("locale") === "automatic" ? null : value("locale") || null,
    timezone: value("timezone") === "automatic" ? null : value("timezone") || null,
    tags: form.getAll("tags").map((tag) => String(tag).trim()).filter(Boolean),
  } : {
    name, protocol: value("protocol"), host: value("host"), port: Number(value("port")),
  };
  if (section === "proxies") {
    const socks4 = ["socks4", "socks4a"].includes(value("protocol"));
    fields.user_id = socks4 ? value("user_id") || null : null;
    fields.username = socks4 ? null : value("username") || null;
    const password = String(form.get("password") ?? "");
    if (socks4 || !fields.username || form.has("clear_password")) fields.password = null;
    else if (password) fields.password = password;
  }
  const response = await mutate(`/${section}${id ? `/${encodeURIComponent(id)}` : ""}`, {
    method: id ? "PATCH" : "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(fields),
  });
  if (!response?.ok) return errorMessage(response);
  const record = await response.json();
  revalidatePath(`/${section}`);
  if (section === "profiles" && listPage !== undefined && Number.isSafeInteger(listPage) && listPage > 0) {
    redirect(profileHref(listPage, id && returnToList ? undefined : record.id, undefined,
      isProfileSection(returnSection) ? returnSection : "overview"));
  }
  redirect(`/${section}/${encodeURIComponent(record.id)}`);
}

/** Resets the saved fingerprint and refreshes the profile fingerprint page. */
export async function resetProfileFingerprint(id: string) {
  const path = `/profiles/${encodeURIComponent(id)}/fingerprint`;
  const response = await mutate(path, { method: "DELETE" });
  if (!response?.ok) return errorMessage(response);
  revalidatePath(path);
  return null;
}
