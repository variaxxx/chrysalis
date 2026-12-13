type SchemaEnum = { enum?: string[] };

/** Loads the choices accepted by the configured profile API. */
export async function readProfileOptions() {
  const base = process.env.CHRYSALIS_API_URL ?? "http://127.0.0.1:8000";
  const response = await fetch(new URL("/openapi.json", base), {
    next: { revalidate: 300 },
    redirect: "error",
    signal: AbortSignal.timeout(5000),
  });
  if (!response.ok) throw new Error("Could not load profile options");
  const document = await response.json() as { components?: { schemas?: Record<string, SchemaEnum> } };
  const timezones = document.components?.schemas?.ProfileTimezone?.enum;
  const locales = document.components?.schemas?.ProfileLocale?.enum;
  if (!timezones?.length || !locales?.length) throw new Error("Profile options are missing from the API schema");
  const names = new Intl.DisplayNames("en", { type: "language", fallback: "none" });
  return {
    timezones,
    locales: locales.map((id) => {
      try {
        const name = names.of(id);
        return { id, label: name ? `${name} (${id})` : id };
      } catch {
        return { id, label: id };
      }
    }),
  };
}

export type ProfileOptions = Awaited<ReturnType<typeof readProfileOptions>>;
