import { linkVariants } from "@heroui/styles";
import Link from "next/link";
import { ApiStatus } from "../features/api-status/api-status";

export const dynamic = "force-dynamic";

/** Renders the chrysalis home page. */
export default function HomePage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-3xl flex-col items-start justify-center gap-5 p-6">
      <h1 className="text-4xl font-semibold tracking-tight">chrysalis</h1>
      <ApiStatus />
      <Link href="/login" className={linkVariants().base({ className: "font-semibold" })}>Sign in</Link>
    </main>
  );
}
