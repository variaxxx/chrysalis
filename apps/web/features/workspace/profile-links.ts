export type ProfileSection = "overview" | "sessions" | "fingerprint" | "data";

/** Recognizes profile tabs used in route segments and return URLs. */
export function isProfileSection(value: unknown): value is ProfileSection {
  return value === "overview" || value === "sessions" || value === "fingerprint" || value === "data";
}

/** Normalizes the page number used by profile routes. */
export function profilePageNumber(value: string | undefined) {
  const page = Number(value);
  return Number.isSafeInteger(page) && page > 0 && page <= Math.floor(Number.MAX_SAFE_INTEGER / 25) ? page : 1;
}

/** Preserves list context when opening a profile or dialog. */
export function profileHref(page: number, id?: string, dialog?: string, section: ProfileSection = "overview") {
  const query = new URLSearchParams();
  if (page > 1) query.set("page", String(page));
  if (dialog) query.set("dialog", dialog);
  const suffix = query.toString();
  return `/profiles${id ? `/${encodeURIComponent(id)}` : ""}${id && section !== "overview" ? `/${section}` : ""}${suffix ? `?${suffix}` : ""}`;
}
