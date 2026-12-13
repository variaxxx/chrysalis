"use client";

import { Ellipsis, Pencil } from "@gravity-ui/icons";
import Link from "next/link";
import { useState } from "react";
import { ProxyDeleteButton } from "./proxy-delete-button";
import { secondary } from "../shared/ui/button-styles";
import { type Proxy } from "./proxy-models";
import { ProxyCheckButton, ProxyCheckStatus } from "./proxy-checks";
import { proxyAddress } from "./proxy-fields";

const columns = ["Name", "Protocol", "Address", "Actions"];
const rowLink = "font-semibold text-slate-900 hover:text-blue-700 after:absolute after:inset-0 focus-visible:outline-none focus-visible:after:outline-2 focus-visible:after:-outline-offset-2 focus-visible:after:outline-blue-600";

/** Provides the check button and menu for one proxy. */
function ProxyControls({ proxy }: { proxy: Proxy }) {
  return (
    <div className="relative z-10 ml-auto flex w-fit flex-wrap items-start justify-end gap-2 has-[details[open]]:z-20">
      <ProxyCheckButton id={proxy.id} />
      <details className="relative">
        <summary className={`${secondary} cursor-pointer list-none`} aria-label={`Actions for ${proxy.name}`}>
          <Ellipsis className="size-5" aria-hidden="true" />
        </summary>
        <div className="absolute right-0 mt-1 min-w-36 rounded-lg bg-white p-1 text-sm shadow-lg">
          <Link href={`/proxies?dialog=${encodeURIComponent(proxy.id)}`} replace scroll={false}
            onClick={(event) => {
              const menu = event.currentTarget.closest("details");
              menu?.removeAttribute("open");
              menu?.querySelector("summary")?.focus();
            }}
            className="flex items-center gap-2 rounded-md p-2 hover:bg-slate-100">
            <Pencil className="size-4" aria-hidden="true" /> Edit
          </Link>
          <ProxyDeleteButton id={proxy.id} name={proxy.name} inMenu />
        </div>
      </details>
    </div>
  );
}

/** Filters the full registry in a table at every viewport width. */
export function ProxyList({ proxies }: { proxies: Proxy[] }) {
  const [query, setQuery] = useState("");
  const term = query.trim().toLowerCase();
  const rows = proxies.map((proxy) => ({
    ...proxy, address: proxyAddress(proxy.host, proxy.port), href: `/proxies/${encodeURIComponent(proxy.id)}`,
  })).filter((proxy) => [proxy.name, proxy.protocol, proxy.address].some((value) => value.toLowerCase().includes(term)));

  return (
    <section aria-label="Saved proxies" className="space-y-4">
      <label className="block max-w-sm text-sm font-medium">
        <span className="sr-only">Search proxies</span>
        <input type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search proxies"
          className="min-h-11 w-full rounded-xl border border-slate-200/80 bg-white px-3 text-sm focus-visible:outline-2 focus-visible:outline-blue-600" />
      </label>
      {rows.length ? (
        <table className="w-full table-fixed rounded-2xl bg-white text-left text-xs sm:text-sm">
          <colgroup>{["23%", "17%", "27%", "33%"].map((width, index) => <col key={index} style={{ width }} />)}</colgroup>
          <thead className="bg-slate-100/80 text-slate-600">
            <tr>{columns.map((column) => (
              <th scope="col" key={column} className="px-1.5 py-3 text-xs font-medium first:rounded-tl-2xl first:pl-2 last:rounded-tr-2xl last:pr-2 last:text-right sm:px-3 sm:first:pl-5 sm:last:pr-5">{column}</th>
            ))}</tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.map((proxy) => (
              <tr key={proxy.id} className="relative [&>*]:transition-colors hover:[&>*]:bg-slate-50 last:[&>:first-child]:rounded-bl-2xl last:[&>:last-child]:rounded-br-2xl [&>td]:px-1.5 [&>td]:py-3 sm:[&>td]:px-3">
                <th scope="row" className="break-words py-3 pr-1.5 pl-2 sm:pr-3 sm:pl-5"><Link href={proxy.href} className={rowLink}>{proxy.name}</Link></th>
                <td className="break-words">{proxy.protocol.toUpperCase()}</td>
                <td className="break-words text-slate-600">{proxy.address}</td>
                <td className="space-y-2 pr-2! sm:pr-5!">
                  <ProxyControls proxy={proxy} />
                  <ProxyCheckStatus id={proxy.id} hideEmpty />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : <p role="status" className="rounded-2xl bg-white p-6 text-sm text-slate-600">No matching proxies</p>}
    </section>
  );
}
