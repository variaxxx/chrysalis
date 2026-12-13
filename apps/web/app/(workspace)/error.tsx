"use client";

/** Lets the user retry a failed workspace data request. */
export default function WorkspaceError({ reset }: { reset: () => void }) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6">
      <h1 className="text-lg font-semibold">Could not load this section</h1>
      <button type="button" onClick={reset} className="mt-3 text-sm font-medium text-blue-700 hover:underline">
        Retry
      </button>
    </section>
  );
}
