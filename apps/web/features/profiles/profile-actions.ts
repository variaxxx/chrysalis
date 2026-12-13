"use server";

import { withListQuery } from "../shared/list-query";
import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { errorMessage, mutate } from "../shared/api/mutations";
import { isProfileSection, profileHref, profilePageNumber, type ProfileSection } from "./profile-links";

/** Deletes a profile and restores the source page when needed. */
export async function deleteProfile(id: string, returnPage?: number, query?: string) {
  const response = await mutate(`/profiles/${encodeURIComponent(id)}`, { method: "DELETE" }, 120_000);
  if (!response?.ok) return { message: await errorMessage(response) };
  revalidatePath("/profiles");
  if (returnPage !== undefined) redirect(withListQuery(profileHref(profilePageNumber(String(returnPage))), new URLSearchParams(query)));
  return null;
}

/** Creates or updates a browser profile and restores the caller's page. */
export async function saveProfile(
  id: string | null, listPage: number | undefined, returnToList: boolean, returnSection: ProfileSection, query: string | undefined, _previous: string | null, form: FormData,
) {
  const value = (key: string) => String(form.get(key) ?? "").trim();
  const fields = {
    name: value("name"), os_type: value("os_type"), proxy_id: value("proxy_id") === "none" ? null : value("proxy_id") || null,
    locale: value("locale") === "automatic" ? null : value("locale") || null,
    timezone: value("timezone") === "automatic" ? null : value("timezone") || null,
    tags: form.getAll("tags").map((tag) => String(tag).trim()).filter(Boolean),
  };
  const response = await mutate(`/profiles${id ? `/${encodeURIComponent(id)}` : ""}`, {
    method: id ? "PATCH" : "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(fields),
  });
  if (!response?.ok) return errorMessage(response);
  const record = await response.json();
  revalidatePath("/profiles");
  if (listPage !== undefined && Number.isSafeInteger(listPage) && listPage > 0) {
    redirect(withListQuery(profileHref(listPage, id && returnToList ? undefined : record.id, undefined,
      isProfileSection(returnSection) ? returnSection : "overview"), new URLSearchParams(id && returnToList ? query : undefined)));
  }
  redirect(`/profiles/${encodeURIComponent(record.id)}`);
}

/** Resets the saved fingerprint and refreshes the profile fingerprint page. */
export async function resetProfileFingerprint(id: string) {
  const path = `/profiles/${encodeURIComponent(id)}/fingerprint`;
  const response = await mutate(path, { method: "DELETE" });
  if (!response?.ok) return errorMessage(response);
  revalidatePath(path);
  return null;
}
