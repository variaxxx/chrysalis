"use server";

import { revalidatePath } from "next/cache";
import { errorMessage, mutate } from "../shared/api/mutations";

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
