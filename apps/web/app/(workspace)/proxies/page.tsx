import { PlugConnection, Plus } from "@gravity-ui/icons";
import Link from "next/link";
import { readApi } from "../../../features/workspace/api";
import { primary, type Proxy } from "../../../features/workspace/models";
import { RowActions } from "../../../features/workspace/row-actions";

/** Lists saved proxies and connection checks in the shared workspace. */
export default async function ProxiesPage() {
  const proxies = await readApi<Proxy[]>("/proxies");

  return (
    <>
      <header className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <h1 className="flex items-center gap-3 text-3xl font-semibold">
          <PlugConnection className="size-7 text-blue-700" aria-hidden="true" /> Proxies
        </h1>
        <Link className={primary} href="/proxies/new"><Plus className="size-4" aria-hidden="true" /> Add proxy</Link>
      </header>
      <section aria-label="Saved proxies" className="rounded-2xl border border-slate-200 bg-white">
        {proxies.length ? (
          <div className="max-sm:overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-slate-600">
                <tr>{["Name", "Protocol", "Address", "Check and actions"].map((heading) => (
                  <th key={heading} scope="col" className="px-4 py-3 font-medium">{heading}</th>
                ))}</tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {proxies.map((proxy) => (
                  <tr key={proxy.id}>
                    <th scope="row" className="px-4 py-3 font-medium"><Link href={`/proxies/${proxy.id}`} className="hover:text-blue-700 hover:underline">{proxy.name}</Link></th>
                    <td className="px-4 py-3">{proxy.protocol.toUpperCase()}</td>
                    <td className="break-all px-4 py-3">{proxy.host.includes(":") ? `[${proxy.host}]` : proxy.host}:{proxy.port}</td>
                    <td className="px-4 py-3"><RowActions section="proxies" id={proxy.id} name={proxy.name} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="space-y-4 p-8 text-sm text-slate-600">
            <p>No proxies yet.</p>
            <Link className={primary} href="/proxies/new"><Plus className="size-4" aria-hidden="true" /> Add your first proxy</Link>
          </div>
        )}
      </section>
    </>
  );
}
