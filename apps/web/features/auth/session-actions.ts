"use server";

import { redirect } from "next/navigation";
import { clearSession, logoutCredential, refreshCredential, tokenRequest } from "./session";

/** Revokes the API login and returns to the sign-in screen. */
export async function signOut() {
  const token = await refreshCredential();
  const response = token ? await tokenRequest("logout", await logoutCredential(token)) : null;
  await clearSession();
  redirect(token && !response?.ok ? "/login?logout=unconfirmed" : "/login");
}
