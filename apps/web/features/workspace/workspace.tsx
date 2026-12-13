import { ArrowRightFromSquare } from "@gravity-ui/icons";
import Image from "next/image";
import Link from "next/link";
import type { ReactNode } from "react";
import { signOut } from "../auth/session-actions";
import { MobileWorkspaceNavigation, WorkspaceNavigation } from "./navigation";

/** Renders the sign-out control for either workspace navigation. */
function SignOutControl() {
  return (
    <form action={signOut}>
      <button
        type="submit"
        className="flex min-h-11 w-full items-center gap-3 rounded-xl px-3 text-sm font-medium text-slate-600 hover:bg-slate-100 hover:text-slate-900"
      >
        <ArrowRightFromSquare className="size-5 shrink-0" aria-hidden="true" />{" "}
        Sign out
      </button>
    </form>
  );
}

/** Keeps the desktop sidebar and mobile menu in the same workspace shell. */
export function Workspace({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-dvh bg-slate-100 text-slate-900 md:grid md:grid-cols-[14.5rem_minmax(0,1fr)] xl:grid-cols-[16rem_minmax(0,1fr)]">
      <MobileWorkspaceNavigation signOut={<SignOutControl />} />

      <aside className="hidden bg-white md:sticky md:top-0 md:flex md:h-dvh md:flex-col md:px-4 md:py-6 xl:px-5">
        <Link
          href="/profiles"
          className="mb-6 flex min-h-11 items-center gap-3 px-3 text-xl font-semibold"
        >
          <Image src="/logo.svg" alt="" width={28} height={20} />
          chrysalis
        </Link>
        <p className="mb-2 px-3 text-xs font-medium text-slate-500">Menu</p>
        <WorkspaceNavigation />
        <div className="mt-auto pt-4">
          <SignOutControl />
        </div>
      </aside>

      <main className="min-w-0 px-4 py-6 sm:px-6 md:py-8 lg:px-8">
        <div className="mx-auto w-full max-w-[90rem]">{children}</div>
      </main>
    </div>
  );
}
