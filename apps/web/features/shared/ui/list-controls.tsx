"use client";

import { ArrowDown, ArrowUp, ChevronsExpandVertical, Magnifier, Xmark } from "@gravity-ui/icons";
import { useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useRef, useState, useTransition, type ReactNode } from "react";
import { type ListField, withListQuery } from "../list-query";
import { ChoiceField } from "./form-fields";

const controlSurface = "min-h-11 w-full rounded-lg border border-slate-200 bg-white text-sm hover:bg-white text-slate-900 focus-visible:border-blue-500 focus-visible:outline-2 focus-visible:outline-blue-500";

type ListState = {
  fields: ListField[];
  values: URLSearchParams;
  pending: boolean;
  change: (key: string, value: string, delay?: number) => void;
  apply: () => void;
  reset: () => void;
  sort: (key: string) => void;
  activeSort: string;
  direction: "ascending" | "descending";
};
const ListContext = createContext<ListState | null>(null);

/** Gives list controls and sortable headers access to the same draft query. */
function useListControls() {
  const context = useContext(ListContext);
  if (!context) throw new Error("List controls require a ListQueryProvider");
  return context;
}

/** Coordinates search debounce, sorting, and navigation for a list. */
export function ListQueryProvider({ path, fields, query, defaultSort, children }: {
  path: string; fields: ListField[]; query: string; defaultSort: string; children: ReactNode;
}) {
  const router = useRouter();
  const [pending, startTransition] = useTransition();
  const [draft, setDraft] = useState(query);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const values = new URLSearchParams(draft);
  const activeSort = values.get("sort") || defaultSort;
  const direction = values.get("order") === "desc" ? "descending" : "ascending";

  useEffect(() => {
    /** Restores the query when using browser Back or Forward. */
    function restore() {
      if (timer.current !== null) clearTimeout(timer.current);
      setDraft(window.location.search);
    }
    window.addEventListener("popstate", restore);
    return () => {
      if (timer.current !== null) clearTimeout(timer.current);
      window.removeEventListener("popstate", restore);
    };
  }, []);

  /** Sends a complete query and resets pagination. */
  function navigate(next: URLSearchParams, delay = 0) {
    if (timer.current !== null) clearTimeout(timer.current);
    const params = new URLSearchParams();
    for (const key of ["q", ...fields.map((field) => field.name), "sort", "order"]) {
      const value = next.get(key)?.trim();
      if (value) params.set(key, value);
    }
    const commit = () => {
      timer.current = null;
      startTransition(() => router.replace(withListQuery(path, params), { scroll: false }));
    };
    if (delay) timer.current = setTimeout(commit, delay);
    else commit();
  }

  /** Updates the draft and applies it with the requested delay. */
  function change(key: string, value: string, delay = 0) {
    const next = new URLSearchParams(values);
    if (value) next.set(key, value);
    else next.delete(key);
    setDraft(next.toString());
    navigate(next, delay);
  }

  /** Clears search and filters while keeping the selected order. */
  function reset() {
    const next = new URLSearchParams(values);
    next.delete("q");
    for (const field of fields) next.delete(field.name);
    setDraft(next.toString());
    navigate(next);
  }

  /** Cycles the selected column through ascending, descending, and default order. */
  function sort(key: string) {
    const next = new URLSearchParams(values);
    if (key === activeSort && direction === "descending") {
      next.delete("sort");
      next.delete("order");
    } else {
      next.set("sort", key);
      if (key === activeSort) next.set("order", "desc");
      else next.delete("order");
    }
    setDraft(next.toString());
    navigate(next);
  }

  return (
    <ListContext.Provider value={{
      fields, values, pending, change, apply: () => navigate(values), reset, sort, activeSort, direction,
    }}>
      {children}
    </ListContext.Provider>
  );
}

/** Renders search and filter controls above the list. */
export function ListControls({ name }: { name: string }) {
  const { fields, values, pending, change, apply } = useListControls();

  return (
    <form aria-busy={pending} className="flex flex-wrap items-end gap-3"
      onSubmit={(event) => { event.preventDefault(); apply(); }}>
      <label className="w-full text-sm font-medium sm:min-w-48 sm:flex-1">
        Search {name}
        <span className="relative mt-1 block">
          <Magnifier className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-slate-500" aria-hidden="true" />
          <input className={`${controlSurface} pr-3 pl-10`} name="q" type="search" maxLength={256}
            value={values.get("q") ?? ""} onChange={(event) => change("q", event.target.value, 300)} />
        </span>
      </label>
      {fields.map((field) => (
        <div key={field.name} className="w-full min-w-0 flex-1 basis-28 sm:max-w-44">
          <ChoiceField name={field.name} label={field.label}
            triggerClassName={`${controlSurface} px-3 shadow-none`}
            options={[
              { id: "all", label: "All" },
              ...field.options.map(({ value, label }) => ({ id: `value:${value}`, label })),
            ]}
            value={values.has(field.name) ? `value:${values.get(field.name)}` : "all"}
            onChange={(key) => change(field.name, key === "all" ? "" : key.slice("value:".length))} />
        </div>
      ))}
      <button type="submit" className="sr-only">Search</button>
      <ResetListFilters />
    </form>
  );
}

/** Clears the filters from the toolbar or the empty state. */
export function ResetListFilters() {
  const { fields, values, reset } = useListControls();
  const active = Boolean(values.get("q") || fields.some(({ name }) => values.has(name)));

  return (
    <button type="button" disabled={!active} onClick={reset}
      className="inline-flex min-h-11 shrink-0 items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 hover:border-slate-400 hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-blue-500 disabled:border-slate-200 disabled:text-slate-400 disabled:hover:bg-white">
      <Xmark className="size-4" aria-hidden="true" /> Reset filters
    </button>
  );
}

/** Shows the selected sort direction and its next action. */
export function ListSortButton({ field, label }: { field: string; label: string }) {
  const { sort, activeSort, direction } = useListControls();
  const active = activeSort === field;
  const Icon = active ? (direction === "ascending" ? ArrowUp : ArrowDown) : ChevronsExpandVertical;
  const action = !active ? "sort ascending" : direction === "ascending" ? "sort descending" : "restore default order";

  return (
    <button type="button" onClick={() => sort(field)} aria-label={`${label}: ${action}`}
      className={`inline-flex min-h-8 max-w-full items-center gap-0.5 rounded px-0.5 text-left hover:text-blue-700 focus-visible:outline-2 focus-visible:outline-blue-600 sm:gap-1.5 ${active ? "text-blue-700" : ""}`}>
      <span className="min-w-0 break-words">{label}</span>
      <Icon className="size-3 shrink-0" aria-hidden="true" />
    </button>
  );
}

/** Marks the sorted table column for assistive technology. */
export function ListTableHeader({ field, label, className }: { field?: string; label: string; className: string }) {
  const { activeSort, direction } = useListControls();

  return (
    <th scope="col" className={className} aria-sort={field && activeSort === field ? direction : undefined}>
      {field ? <ListSortButton field={field} label={label} /> : label}
    </th>
  );
}
