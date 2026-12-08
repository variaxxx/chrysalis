export const dynamic = "force-dynamic";

/** Displays the backend connection status. */
export default async function HomePage() {
  const apiUrl = process.env.CHRYSALIS_API_URL ?? "http://127.0.0.1:8000";
  const response = await fetch(new URL("/health", apiUrl), {
    cache: "no-store",
    signal: AbortSignal.timeout(2000),
  }).catch(() => null);

  return (
    <main>
      <h1>Chrysalis</h1>
      <p>{response?.ok ? "API доступен" : "API недоступен"}</p>
    </main>
  );
}
