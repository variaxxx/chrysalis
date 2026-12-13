import { cache } from "react";
import { findApi } from "../shared/api/api";
import type { Profile } from "./profile-models";

/** Recognizes identifiers accepted by the profile API. */
export function isProfileId(id: string) {
  return /^[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}$/i.test(id);
}

/** Reads the profile once per request for its layout and current section. */
export const findProfile = cache(async (id: string) => {
  if (!isProfileId(id)) return null;
  return findApi<Profile>(`/profiles/${encodeURIComponent(id)}`);
});
