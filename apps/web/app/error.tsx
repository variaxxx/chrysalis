"use client";

import { primary } from "../features/shared/ui/button-styles";

/** Lets the user retry a failed page without losing the current URL. */
export default function PageError({ retry }: { retry: () => void }) {
  return (
    <section className="grid min-h-[65dvh] place-items-center px-4 py-8">
      <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 sm:p-10">
        <h1 className="text-2xl font-semibold text-slate-900">Could not load this page</h1>
        <p className="mt-2 text-slate-600">The service may be temporarily unavailable. Try again in a moment.</p>
        <button type="button" className={`${primary} mt-6`} onClick={retry}>Try again</button>
      </div>
    </section>
  );
}
