import { ApiStatus } from "../features/api-status/api-status";

export const dynamic = "force-dynamic";

/** Renders the Chrysalis home page. */
export default function HomePage() {
  return (
    <main>
      <h1>Chrysalis</h1>
      <ApiStatus />
    </main>
  );
}
