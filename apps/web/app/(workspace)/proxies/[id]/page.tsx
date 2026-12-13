import Link from "next/link";
import { readApi } from "../../../../features/workspace/api";
import { RecordForm } from "../../../../features/workspace/record-form";
import { RowActions } from "../../../../features/workspace/row-actions";
import { secondary, type Proxy } from "../../../../features/workspace/models";

/** Opens a saved proxy and its create or edit form. */
export default async function ProxyPage({ params, searchParams }: {
  params: Promise<{ id: string }>; searchParams: Promise<{ edit?: string }>;
}) {
  const { id } = await params;
  const { edit } = await searchParams;
  const proxy = id === "new" ? undefined : await readApi<Proxy>(`/proxies/${encodeURIComponent(id)}`);

  return (
    <>
      <Link href="/proxies" className="text-sm font-medium text-blue-700 hover:underline">Proxies</Link>
      <h1 className="my-4 text-3xl font-semibold">{proxy ? edit ? "Edit proxy" : proxy.name : "Add proxy"}</h1>
      {!proxy || edit ? <RecordForm section="proxies" proxy={proxy} /> : (
        <section className="max-w-2xl space-y-4 rounded-2xl border border-slate-200 bg-white p-6">
          <dl className="grid grid-cols-2 gap-4 text-sm">
            {Object.entries({
              Protocol: proxy.protocol.toUpperCase(), Host: proxy.host, Port: proxy.port,
              ...(proxy.protocol.startsWith("socks4") ? { "User ID": proxy.user_id ?? "—" }
                : { Username: proxy.username ?? "—", Password: proxy.has_password ? "Saved" : "—" }),
            }).map(([label, value]) => <div key={label}><dt className="text-slate-600">{label}</dt><dd className="font-medium">{value}</dd></div>)}
          </dl>
          <Link className={secondary} href={`/proxies/${id}?edit=1`}>Edit proxy</Link>
          <RowActions section="proxies" id={id} name={proxy.name} />
        </section>
      )}
    </>
  );
}
