"use server";

import { redirect } from "next/navigation";
import { authRequest, readTokenPair, saveSession } from "./session";

type SignInState = { status: "idle" } | { status: "error"; message: string };

/** Exchanges credentials for an authenticated web session. */
export async function signIn(_: SignInState, data: FormData): Promise<SignInState> {
  const username = data.get("username");
  const password = data.get("password");

  if (typeof username !== "string" || !username.trim() || username.length > 128 ||
      typeof password !== "string" || !password || password.length > 1024) {
    return { status: "error", message: "Check your username and password." };
  }

  const unavailable: SignInState = {
    status: "error",
    message: "Sign-in is unavailable. Try again later.",
  };

  const response = await authRequest("login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!response) return unavailable;

  if (response.status === 401) {
    return { status: "error", message: "Incorrect username or password." };
  }
  if (response.status === 429) {
    return { status: "error", message: "Too many attempts. Try again in a minute." };
  }
  if (!response.ok) return unavailable;

  const tokens = await readTokenPair(response);
  if (!tokens) return unavailable;

  await saveSession(tokens);
  redirect("/");
}
