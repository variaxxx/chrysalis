import { cookies } from "next/headers";

export const accessCookie = "chrysalis_access";
export const refreshCookie = "chrysalis_refresh";
const sessionSeconds = 7 * 24 * 60 * 60;

type TokenPair = {
  access_token: string;
  refresh_token: string;
  expires_in: number;
};

type RefreshResult = TokenPair | "expired" | "unavailable";
const rotations = new Map<string, Promise<RefreshResult>>();

/** Calls the configured authentication API without caching credentials. */
export async function authRequest(path: string, init?: RequestInit) {
  try {
    const base = process.env.CHRYSALIS_API_URL ?? "http://127.0.0.1:8000";
    return await fetch(new URL(`/api/auth/${path}`, base), {
      ...init,
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(5000),
    });
  } catch {
    return null;
  }
}

/** Parses a successful token exchange. */
export async function readTokenPair(response: Response): Promise<TokenPair | null> {
  const tokens = await response.json().catch(() => null);
  if (tokens?.token_type !== "bearer" ||
      typeof tokens.access_token !== "string" || !tokens.access_token ||
      typeof tokens.refresh_token !== "string" ||
      !/^[A-Za-z0-9_-]{43}$/.test(tokens.refresh_token) ||
      !Number.isSafeInteger(tokens.expires_in) || tokens.expires_in <= 0) {
    return null;
  }
  return tokens;
}

const cookieOptions = {
  httpOnly: true,
  secure: process.env.NODE_ENV === "production",
  sameSite: "lax" as const,
  path: "/",
};

type CookieWriter = Pick<Awaited<ReturnType<typeof cookies>>, "set">;

/** Writes rotated credentials to the outgoing response. */
export function writeSession(jar: CookieWriter, tokens: TokenPair) {
  jar.set(accessCookie, tokens.access_token, { ...cookieOptions, maxAge: tokens.expires_in });
  jar.set(refreshCookie, tokens.refresh_token, { ...cookieOptions, maxAge: sessionSeconds });
}

/** Saves the pair from a server action. */
export async function saveSession(tokens: TokenPair) {
  writeSession(await cookies(), tokens);
}

/** Removes local login credentials. */
export async function clearSession() {
  const jar = await cookies();
  jar.delete(accessCookie);
  jar.delete(refreshCookie);
}

/** Retries a protected request once after a successful token rotation. */
export async function withSession(
  access: string | undefined,
  refresh: string | undefined,
  send: (access: string | undefined) => Promise<Response | null>,
) {
  const response = await send(access);
  if (response?.status !== 401 || !refresh) return { response };

  const rotated = await rotateSession(refresh);
  if (rotated === "expired") return { response };
  if (rotated === "unavailable") return { response: null };

  return { response: await send(rotated.access_token), tokens: rotated };
}

/** Sends a refresh credential to a token endpoint. */
export function tokenRequest(path: "refresh" | "logout", token: string) {
  return authRequest(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: token }),
  });
}

/** Reads the current refresh credential on the server. */
export async function refreshCredential() {
  return (await cookies()).get(refreshCookie)?.value;
}

/** Shares a rotation across overlapping requests in this web process. */
export function rotateSession(token: string): Promise<RefreshResult> {
  const existing = rotations.get(token);
  if (existing) return existing;

  const rotation = (async (): Promise<RefreshResult> => {
    const response = await tokenRequest("refresh", token);
    if (response?.status === 401) return "expired";
    if (!response?.ok) return "unavailable";
    return await readTokenPair(response) ?? "unavailable";
  })();
  rotations.set(token, rotation);
  void rotation.then((result) => {
    if (typeof result === "string") {
      rotations.delete(token);
    } else {
      setTimeout(() => rotations.delete(token), 5000).unref();
    }
  });
  return rotation;
}

/** Waits for any local rotation before selecting the credential to revoke. */
export async function logoutCredential(token: string) {
  const rotated = await rotations.get(token);
  return typeof rotated === "object" ? rotated.refresh_token : token;
}
