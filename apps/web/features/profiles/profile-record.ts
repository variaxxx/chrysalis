import { cache } from "react";
import { findApi } from "../shared/api/api";
import type { Profile } from "./profile-models";

/** Reads the profile once per request for its layout and current section. */
export const findProfile = cache((id: string) => findApi<Profile>(`/profiles/${encodeURIComponent(id)}`));
