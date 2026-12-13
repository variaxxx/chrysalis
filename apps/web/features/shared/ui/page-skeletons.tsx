import type { ReactNode } from "react";

/** Announces a loading state while hiding the placeholder shapes. */
export function LoadingState({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div role="status" className="motion-safe:animate-pulse">
      <span className="sr-only">{label}</span>
      <div aria-hidden="true">{children}</div>
    </div>
  );
}

/** Draws a single placeholder shape. */
export function Placeholder({ className }: { className: string }) {
  return <div className={`rounded-lg bg-slate-200 ${className}`} />;
}

/** Mirrors the registry header, filter controls, and responsive results. */
export function RegistrySkeleton({ profiles = false }: { profiles?: boolean }) {
  const columns = profiles ? ["w-3/4", "w-2/3", "w-1/2", "w-3/4", "w-2/3", "w-3/4", "w-2/3"]
    : ["w-3/4", "w-2/3", "w-4/5", "w-2/3"];
  const grid = profiles ? "grid-cols-[18%_8%_12%_14%_12%_16%_20%]" : "grid-cols-[23%_17%_27%_33%]";

  return (
    <LoadingState label={profiles ? "Loading profiles" : "Loading proxies"}>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <Placeholder className="h-9 w-36" />
          <div className="flex gap-2">
            {profiles && <Placeholder className="h-10 w-24" />}
            <Placeholder className="h-10 w-32" />
          </div>
        </div>
        <div className="flex flex-wrap items-end gap-3">
          <div className="w-full space-y-2 sm:flex-1">
            <Placeholder className="h-3 w-24" />
            <Placeholder className="h-11 w-full" />
          </div>
          <Placeholder className="h-11 w-28" />
          {profiles && <Placeholder className="h-11 w-28" />}
          <Placeholder className="h-11 w-28" />
        </div>
        <div className={`overflow-hidden rounded-2xl bg-white ${profiles ? "hidden xl:block" : ""}`}>
          <div className={`grid bg-slate-100 p-4 ${grid}`}>
            {columns.map((width, index) => <Placeholder key={index} className={`h-3 ${width}`} />)}
          </div>
          {Array.from({ length: 5 }, (_, row) => (
            <div key={row} className={`grid items-center border-t border-slate-100 p-4 ${grid}`}>
              {columns.map((width, index) => (
                <Placeholder key={index} className={`${index === columns.length - 1 ? "h-8 justify-self-end" : "h-4"} ${width}`} />
              ))}
            </div>
          ))}
        </div>
        {profiles && (
          <div className="grid gap-3 md:grid-cols-2 xl:hidden">
            {Array.from({ length: 4 }, (_, card) => (
              <div key={card} className="space-y-4 rounded-2xl border border-slate-200 bg-white p-4">
                <div className="flex justify-between gap-3">
                  <Placeholder className="h-5 w-1/2" />
                  <Placeholder className="h-5 w-16" />
                </div>
                <Placeholder className="h-4 w-2/3" />
                <Placeholder className="ml-auto h-10 w-24" />
              </div>
            ))}
          </div>
        )}
      </div>
    </LoadingState>
  );
}

/** Mirrors a settings panel inside a detail screen. */
export function SettingsSkeleton() {
  return (
    <div className="space-y-5 rounded-2xl bg-white p-5 sm:p-6">
      <Placeholder className="h-5 w-36" />
      <div className="grid grid-cols-2 gap-5 lg:grid-cols-3">
        {Array.from({ length: 4 }, (_, field) => (
          <div key={field} className="space-y-2">
            <Placeholder className="h-3 w-16" />
            <Placeholder className="h-4 w-24 max-w-full" />
          </div>
        ))}
      </div>
    </div>
  );
}

/** Mirrors the shared layout of profile and proxy detail views. */
export function DetailSkeleton({ profile = false }: { profile?: boolean }) {
  return (
    <LoadingState label={profile ? "Loading profile" : "Loading proxy"}>
      <div className="mx-auto max-w-6xl space-y-4">
        <Placeholder className="h-4 w-36" />
        <div className="grid gap-4 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
          <div className="space-y-4 rounded-2xl bg-white p-5 sm:p-6">
            <Placeholder className="h-8 w-2/3" />
            <Placeholder className="h-4 w-1/2" />
            <div className="flex gap-2">
              <Placeholder className="h-10 w-24" />
              <Placeholder className="h-10 w-24" />
            </div>
          </div>
          <div className="space-y-4 rounded-2xl bg-white p-5 sm:p-6">
            <Placeholder className="h-5 w-32" />
            <Placeholder className="h-4 w-1/2" />
            <Placeholder className="h-10 w-full" />
          </div>
        </div>
        {profile && (
          <div className="flex gap-2 overflow-hidden py-1">
            {Array.from({ length: 4 }, (_, tab) => <Placeholder key={tab} className="h-10 w-24 shrink-0" />)}
          </div>
        )}
        <SettingsSkeleton />
      </div>
    </LoadingState>
  );
}
