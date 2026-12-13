import { Pencil } from "@gravity-ui/icons";
import Link from "next/link";
import { redirect } from "next/navigation";
import { ProxyDeleteButton } from "../../../../features/proxies/proxy-delete-button";
import { secondary } from "../../../../features/shared/ui/button-styles";
import { ProxyBreadcrumb } from "../../../../features/proxies/proxy-breadcrumb";
import { ProxyCheckButton, ProxyCheckStatus } from "../../../../features/proxies/proxy-checks";
import { isSocks4, proxyAddress } from "../../../../features/proxies/proxy-fields";
import { ProxyForm } from "../../../../features/proxies/proxy-form";
import { readProxy } from "../../../../features/proxies/proxy-record";

/** Shows the connection settings and check controls for a saved proxy. */
export default async function ProxyPage({ params, searchParams }: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ edit?: string; dialog?: string }>;
}) {
  const { id } = await params;
  const query = await searchParams;
  const href = `/proxies/${encodeURIComponent(id)}`;
  if (query.edit === "1") redirect(`${href}?dialog=edit`);
  const proxy = await readProxy(id);
  const fields = {
    Protocol: proxy.protocol.toUpperCase(),
    Host: proxy.host,
    Port: proxy.port,
    ...(isSocks4(proxy.protocol)
      ? { "User ID": proxy.user_id ?? "—" }
      : { Username: proxy.username ?? "—", Password: proxy.has_password ? "Saved" : "—" }),
  };

  return (
    <div className="mx-auto max-w-6xl space-y-4">
      <ProxyBreadcrumb title={proxy.name} />
      <header className="grid gap-4 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
        <div className="flex min-w-0 flex-col items-start justify-between gap-6 rounded-2xl bg-white p-5 sm:p-6">
          <div className="min-w-0">
            <h1 className="break-words text-2xl font-semibold sm:text-3xl">{proxy.name}</h1>
            <p className="mt-1 break-words text-sm text-slate-600">
              {fields.Protocol} <span aria-hidden="true">·</span> {proxyAddress(proxy.host, proxy.port)}
            </p>
          </div>
          <div className="flex flex-wrap items-start gap-2">
            <Link className={secondary} href={`${href}?dialog=edit`} replace scroll={false}>
              <Pencil className="size-4" aria-hidden="true" /> Edit proxy
            </Link>
            <ProxyDeleteButton id={proxy.id} name={proxy.name} />
          </div>
        </div>
        <section aria-labelledby="proxy-check-heading" className="flex min-w-0 flex-col gap-3 rounded-2xl bg-white p-5 sm:p-6">
          <h2 id="proxy-check-heading" className="text-base font-semibold">Connection check</h2>
          <ProxyCheckStatus id={proxy.id} />
          <ProxyCheckButton id={proxy.id} prominent />
        </section>
      </header>
      <section aria-labelledby="proxy-settings-heading" className="space-y-5 rounded-2xl bg-white p-5 sm:p-6">
        <h2 id="proxy-settings-heading" className="text-base font-semibold">Connection settings</h2>
        <dl className="grid grid-cols-2 gap-5 lg:grid-cols-3">
          {Object.entries(fields).map(([label, value]) => (
            <div key={label} className="min-w-0 text-sm">
              <dt className="text-slate-600">{label}</dt>
              <dd className="mt-0.5 break-words font-medium">{value}</dd>
            </div>
          ))}
        </dl>
      </section>
      {query.dialog === "edit" && <ProxyForm proxy={proxy} closeHref={href} />}
    </div>
  );
}
