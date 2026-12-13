import { proxyProtocols } from "../../../features/proxies/proxy-fields";
import { listQuery, withListQuery, type ListField, type SearchParams } from "../../../features/shared/list-query";
import { ListControls, ListQueryProvider, ResetListFilters } from "../../../features/shared/ui/list-controls";
import { PlugConnection, Plus } from "@gravity-ui/icons";
import Link from "next/link";
import { readApi } from "../../../features/shared/api/api";
import { primary } from "../../../features/shared/ui/button-styles";
import { type Proxy } from "../../../features/proxies/proxy-models";
import { ProxyForm } from "../../../features/proxies/proxy-form";
import { ProxyList } from "../../../features/proxies/proxy-list";

const fields: ListField[] = [
  { name: "protocol", label: "Protocol", options: proxyProtocols.map((value) => ({value, label: value.toUpperCase()})) },
];
/** Lists saved proxies and opens their forms over the registry. */
export default async function ProxiesPage({ searchParams }: {
  searchParams: Promise<SearchParams>;
}) {
  const query = await searchParams;
  const { dialog } = query;
  const filters = listQuery(query, fields, ["name", "protocol", "address"]);
  const filtered = filters.has("q") || filters.has("protocol");
  const listHref = withListQuery("/proxies", filters);
  const createHref = withListQuery("/proxies?dialog=new", filters);
  const proxies = await readApi<Proxy[]>(listHref);
  const editing = proxies.find((proxy) => proxy.id === dialog);

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-x-6 gap-y-4">
        <div className="flex items-center gap-3">
          <h1 className="text-3xl font-semibold">Proxies</h1>
          <span className="rounded-full bg-slate-200/70 px-2.5 py-0.5 text-sm font-medium tabular-nums text-slate-700"
            aria-label={`${proxies.length} proxies`}>{proxies.length}</span>
        </div>
        <Link className={primary} href={createHref} replace scroll={false}>
          <Plus className="size-4" aria-hidden="true" /> Add proxy
        </Link>
      </header>
      <ListQueryProvider path="/proxies" fields={fields} query={filters.toString()} defaultSort="name">
        <ListControls name="proxies" />
        {proxies.length ? <ProxyList proxies={proxies} query={filters.toString()} /> : (
          <div className="grid justify-items-center gap-4 rounded-2xl bg-white px-5 py-12 text-center sm:py-16">
            <PlugConnection className="size-9 text-slate-400" aria-hidden="true" />
            <h2 className="text-lg font-semibold">{filtered ? "No matching proxies" : "No proxies yet"}</h2>
            {filtered ? <ResetListFilters /> : (
            <Link className={primary} href={createHref} replace scroll={false}>
              <Plus className="size-4" aria-hidden="true" /> Add proxy
            </Link>
            )}
          </div>
        )}
      </ListQueryProvider>

      {(dialog === "new" || editing) && <ProxyForm key={String(dialog)} proxy={editing} closeHref={listHref} listHref={listHref} />}
    </div>
  );
}
