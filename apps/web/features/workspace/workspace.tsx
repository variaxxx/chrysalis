import { ArrowRightFromSquare } from "@gravity-ui/icons";
import Image from "next/image";
import Link from "next/link";
import type { ReactNode } from "react";
import { signOut } from "../auth/session-actions";
import { WorkspaceNavigation } from "./navigation";

/** Aligns desktop navigation and the workspace while keeping mobile controls compact. */
export function Workspace({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-dvh bg-slate-50 text-slate-900 md:grid md:grid-cols-[14.5rem_minmax(0,1fr)] xl:grid-cols-[16rem_minmax(0,1fr)]">
      <aside className="grid grid-cols-[1fr_auto] items-center gap-x-3 gap-y-3 bg-white px-4 py-3 md:sticky md:top-0 md:flex md:h-dvh md:flex-col md:items-stretch md:gap-0 md:px-4 md:py-6 xl:px-5">
        <Link href="/profiles" className="flex min-h-11 items-center gap-3 px-2 text-xl font-semibold tracking-tight md:mb-6 md:px-3">
          <Image src="/logo.svg" alt="" width={28} height={20} />
          chrysalis
        </Link>
        <div className="col-span-2 row-start-2">
          <WorkspaceNavigation />
        </div>
        <form action={signOut} className="col-start-2 row-start-1 md:mt-auto md:pt-4">
          <button type="submit" className="flex min-h-11 w-full items-center gap-3 rounded-xl px-3 text-sm font-medium text-slate-600 hover:bg-slate-100 hover:text-slate-900">
            <ArrowRightFromSquare className="size-5 shrink-0" aria-hidden="true" /> Sign out
          </button>
        </form>
      </aside>

      <main className="min-w-0 px-4 py-6 sm:px-6 md:py-8 lg:px-8">
        <div className="mx-auto w-full max-w-[90rem]">{children}</div>
      </main>
    </div>
  );
}
