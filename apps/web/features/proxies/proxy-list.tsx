"use client";

import { Ellipsis, Pencil } from "@gravity-ui/icons";
import Link from "next/link";
import { ListTableHeader } from "../shared/ui/list-controls";
import { withListQuery } from "../shared/list-query";
import { ProxyDeleteButton } from "./proxy-delete-button";
import { secondary } from "../shared/ui/button-styles";
import { type Proxy } from "./proxy-models";
import { ProxyCheckButton, ProxyCheckStatus } from "./proxy-checks";
import { proxyAddress } from "./proxy-fields";

const columns = [
  { label: "Name", field: "name" },
  { label: "Protocol", field: "protocol" },
  { label: "Address", field: "address" },
  { label: "Actions" },
];
const rowLink = "font-semibold text-slate-900 hover:text-blue-700 after:absolute after:inset-0 focus-visible:outline-none focus-visible:after:outline-2 focus-visible:after:-outline-offset-2 focus-visible:after:outline-blue-600";

/** Provides the check button and menu for one proxy. */
function ProxyControls({ proxy, query }: { proxy: Proxy; query: string }) {
  return (
    <div className="relative z-10 ml-auto flex w-fit flex-wrap items-start justify-end gap-2 has-[details[open]]:z-20">
      <ProxyCheckButton id={proxy.id} />
      <details className="relative">
        <summary className={`${secondary} cursor-pointer list-none`} aria-label={`Actions for ${proxy.name}`}>
          <Ellipsis className="size-5" aria-hidden="true" />
        </summary>
        <div className="absolute right-0 mt-1 min-w-36 rounded-lg bg-white p-1 text-sm shadow-lg">
          <Link href={withListQuery(`/proxies?dialog=${encodeURIComponent(proxy.id)}`, new URLSearchParams(query))} replace scroll={false}
            onClick={(event) => {
              const menu = event.currentTarget.closest("details");
              menu?.removeAttribute("open");
              menu?.querySelector("summary")?.focus();
            }}
            className="flex items-center gap-2 rounded-md p-2 hover:bg-slate-100">
            <Pencil className="size-4" aria-hidden="true" /> Edit
          </Link>
          <ProxyDeleteButton id={proxy.id} name={proxy.name} query={query} inMenu />
        </div>
      </details>
    </div>
  );
}

/** Renders the server-selected proxy rows. */
export function ProxyList({ proxies, query }: { proxies: Proxy[]; query: string }) {
  const rows = proxies.map((proxy) => ({
    ...proxy, address: proxyAddress(proxy.host, proxy.port), href: `/proxies/${encodeURIComponent(proxy.id)}`,
  }));

  return (
    <section aria-label="Saved proxies" className="space-y-4">
        <table className="w-full table-fixed rounded-2xl bg-white text-left text-xs sm:text-sm">
          <colgroup>{["23%", "17%", "27%", "33%"].map((width, index) => <col key={index} style={{ width }} />)}</colgroup>
          <thead className="bg-slate-100/80 text-slate-600">
            <tr>{columns.map((column) => (
              <ListTableHeader key={column.label} label={column.label} field={column.field}
                className="px-1.5 py-2 text-xs font-medium first:rounded-tl-2xl first:pl-2 last:rounded-tr-2xl last:pr-2 last:text-right sm:px-3 sm:first:pl-5 sm:last:pr-5" />
            ))}</tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.map((proxy) => (
              <tr key={proxy.id} className="relative [&>*]:transition-colors hover:[&>*]:bg-slate-50 last:[&>:first-child]:rounded-bl-2xl last:[&>:last-child]:rounded-br-2xl [&>td]:px-1.5 [&>td]:py-3 sm:[&>td]:px-3">
                <th scope="row" className="break-words py-3 pr-1.5 pl-2 sm:pr-3 sm:pl-5"><Link href={proxy.href} className={rowLink}>{proxy.name}</Link></th>
                <td className="break-words">{proxy.protocol.toUpperCase()}</td>
                <td className="break-words text-slate-600">{proxy.address}</td>
                <td className="space-y-2 pr-2! sm:pr-5!">
                  <ProxyControls proxy={proxy} query={query} />
                  <ProxyCheckStatus id={proxy.id} hideEmpty />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
    </section>
  );
}
