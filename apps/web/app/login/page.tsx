import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { SignInForm } from "../../features/auth/sign-in-form";
import { LoginWave } from "./login-wave";

export const metadata: Metadata = {
  title: "Sign in | chrysalis",
  description: "Sign in to the chrysalis browser profile manager",
};

/** Renders the chrysalis sign-in page. */
export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ logout?: string }>;
}) {
  const { logout } = await searchParams;

  return (
    <main className="relative grid min-h-dvh grid-rows-[auto_1fr] lg:grid-cols-[minmax(0,0.95fr)_minmax(0,1.05fr)] lg:grid-rows-1 lg:gap-4 lg:p-4">
      <header className="z-10 px-6 pt-7 sm:px-10 lg:absolute lg:left-4 lg:top-4 lg:px-10 lg:pt-10">
        <Link
          href="/"
          className="inline-flex items-center gap-3 text-lg font-semibold"
          aria-label="chrysalis home"
        >
          <Image src="/logo.svg" alt="" width={32} height={22} />
          chrysalis
        </Link>
      </header>

      <div className="hidden overflow-hidden rounded-[2rem] border border-slate-200/80 pt-24 lg:grid lg:grid-rows-[minmax(12rem,1fr)_auto]">
        <div aria-hidden="true" className="relative overflow-hidden">
          <LoginWave />
        </div>
        <p className="max-w-[13ch] px-10 pt-2 pb-10 text-5xl leading-[1.05] font-semibold text-accent xl:text-6xl">
          Browser profile manager
        </p>
      </div>

      <div className="grid place-items-center px-6 pt-10 pb-24 sm:px-10 lg:py-12">
        <div className="w-full max-w-96">
          {logout === "unconfirmed" && (
            <p role="status" className="mb-5">
              You signed out here. The server could not confirm session
              revocation.
            </p>
          )}
          <SignInForm />
        </div>
      </div>
    </main>
  );
}
