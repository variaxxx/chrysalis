"use server";

import { cookies } from "next/headers";

type SignInState = { status: "idle" | "success" } | { status: "error"; message: string };

/** Exchanges credentials for a short-lived access cookie. */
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

  let response: Response;
  try {
    const apiUrl = process.env.CHRYSALIS_API_URL ?? "http://127.0.0.1:8000";
    response = await fetch(new URL("/api/auth/login", apiUrl), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(5000),
    });
  } catch {
    return unavailable;
  }

  if (response.status === 401) {
    return { status: "error", message: "Incorrect username or password." };
  }
  if (response.status === 429) {
    return { status: "error", message: "Too many attempts. Try again in a minute." };
  }
  if (!response.ok) return unavailable;

  const tokens = await response.json().catch(() => null);
  if (typeof tokens?.access_token !== "string" || !tokens.access_token ||
      tokens.token_type !== "bearer" || !Number.isSafeInteger(tokens.expires_in) ||
      tokens.expires_in <= 0) {
    return unavailable;
  }

  (await cookies()).set("chrysalis_access", tokens.access_token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: tokens.expires_in,
  });
  return { status: "success" };
}
