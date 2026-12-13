"use server";

import { withListQuery } from "../shared/list-query";
import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { isApiUnavailable, unavailableMessage } from "../shared/api/failure";
import { errorMessage, mutate } from "../shared/api/mutations";
import type { Proxy, ProxyCheck } from "./proxy-models";
import { isSocks4, type ProxyFormErrors, type ProxyFormField } from "./proxy-fields";

/** Deletes a proxy or explains where to remove existing assignments. */
export async function deleteProxy(id: string, query?: string) {
  const path = `/proxies/${encodeURIComponent(id)}`;
  const response = await mutate(path, { method: "DELETE" });
  if (response?.status === 409) {
    return {
      message: "Remove or replace this proxy in the profiles that use it, then try again.",
      link: { href: "/profiles", label: "Open Profiles" },
    };
  }
  if (!response?.ok) return { message: await errorMessage(response) };
  revalidatePath("/proxies");
  revalidatePath(path);
  revalidatePath("/profiles");
  redirect(withListQuery("/proxies", new URLSearchParams(query)));
}

/** Checks one saved proxy without storing the result on the server. */
export async function checkProxy(id: string): Promise<ProxyCheck | string> {
  const response = await mutate(`/proxies/${encodeURIComponent(id)}/check`, { method: "POST" });
  return response?.ok ? response.json() : errorMessage(response);
}

/** Matches validation failures from a merged proxy configuration to form fields. */
function proxyErrorField(message: string): ProxyFormField | undefined {
  if (message.includes("hostname")) return "host";
  if (message.includes("requires a username") || message.includes("usernames")) return "username";
  if (message.includes("password") || message.includes("255 bytes")) return "password";
  if (message.includes("user_id")) return "user_id";
}

/** Returns field errors without echoing submitted credentials. */
async function proxyFormErrors(response: Response | null, socks4: boolean): Promise<ProxyFormErrors> {
  if (isApiUnavailable(response)) return { form: unavailableMessage };
  const detail = (await response?.json().catch(() => null))?.detail;
  if (response?.status === 409) return { name: "A proxy with this name already exists." };
  if (response?.status === 404) return { form: "This proxy no longer exists." };
  if (Array.isArray(detail)) {
    const errors: ProxyFormErrors = {};
    for (const issue of detail) {
      const field: unknown = issue?.loc?.[1];
      if (typeof issue?.msg !== "string") continue;
      if (field === "name" || field === "protocol" || field === "host" || field === "port" ||
          field === "username" || field === "user_id" || field === "password") {
        errors[field] = field === "password" ? "Enter a valid password." : issue.msg;
      } else {
        const key = proxyErrorField(String(issue.msg)) ?? "form";
        errors[key] = issue.msg;
      }
    }
    return Object.keys(errors).length ? errors : { form: "Check the submitted fields." };
  }
  if (response?.status === 400 && typeof detail === "string") {
    const field = detail.includes("identifier") ? (socks4 ? "user_id" : "username") : proxyErrorField(detail);
    return { [field ?? "form"]: detail };
  }
  return { form: "Saving could not be confirmed. Check the proxy before trying again." };
}

/** Saves a proxy, sending only changed settings and explicit credential resets. */
export async function saveProxy(proxy: Proxy | null, form: FormData): Promise<{ id: string; changed: boolean } | { errors: ProxyFormErrors }> {
  const name = String(form.get("name") ?? "").trim();
  const host = String(form.get("host") ?? "").trim();
  const port = Number(form.get("port"));
  const protocol = String(form.get("protocol") ?? "");
  const socks4 = isSocks4(protocol);
  const username = socks4 ? null : String(form.get("username") ?? "") || null;
  const user_id = socks4 ? String(form.get("user_id") ?? "") || null : null;
  const password = socks4 ? "" : String(form.get("password") ?? "");
  const clearPassword = socks4 || !username || form.has("clear_password");
  if (!username && password) return { errors: { username: "Enter a username to save a password." } };
  if ((protocol === "http" || protocol === "https") && username?.includes(":")) {
    return { errors: { username: "HTTP proxy usernames cannot include a colon." } };
  }
  if (protocol === "socks5" || protocol === "socks5h") {
    const encoder = new TextEncoder();
    const errors: ProxyFormErrors = {};
    if (username && encoder.encode(username).length > 255) errors.username = "Use up to 255 bytes in UTF-8.";
    if (encoder.encode(password).length > 255) errors.password = "Use up to 255 bytes in UTF-8.";
    if (Object.keys(errors).length) return { errors };
  }

  const values = { name, protocol, host, port, username, user_id };
  const fields: Record<string, unknown> = {};
  for (const key of Object.keys(values) as (keyof typeof values)[]) {
    if (!proxy || values[key] !== proxy[key]) fields[key] = values[key];
  }
  if (clearPassword && (proxy?.has_password || (proxy?.username && !username))) fields.password = null;
  if (!clearPassword && password) fields.password = password;

  const path = proxy ? `/proxies/${encodeURIComponent(proxy.id)}` : "/proxies";
  if (proxy && !Object.keys(fields).length) return { id: proxy.id, changed: false };
  const response = await mutate(path, {
    method: proxy ? "PATCH" : "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(fields),
  });
  if (!response?.ok) return { errors: await proxyFormErrors(response, socks4) };
  const record: Proxy = await response.json();
  revalidatePath("/proxies");
  if (proxy) revalidatePath(path);
  revalidatePath("/profiles");
  revalidatePath("/profiles/[id]", "layout");
  return { id: record.id, changed: true };
}
