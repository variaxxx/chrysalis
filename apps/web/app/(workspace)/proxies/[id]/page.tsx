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
import { profileHref, profilePageNumber } from "../../../../features/profiles/profile-links";
import type { Profile } from "../../../../features/profiles/profile-models";
import { readApi } from "../../../../features/shared/api/api";
import { BrowserStatus } from "../../../../features/viewer/browser-status-badge";

const pageSize = 25;

/** Shows the connection settings, check controls and assigned profiles. */
export default async function ProxyPage({ params, searchParams }: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ edit?: string; dialog?: string; profilesPage?: string }>;
}) {
  const { id } = await params;
  const query = await searchParams;
  const href = `/proxies/${encodeURIComponent(id)}`;
  const page = profilePageNumber(query.profilesPage);
  /** Builds a proxy URL with the current list and dialog context. */
  function proxyHref(target: number, dialog?: string) {
    const params = new URLSearchParams();
    if (target > 1) params.set("profilesPage", String(target));
    if (dialog === "edit") params.set("dialog", dialog);
    return params.size ? `${href}?${params}` : href;
  }
  if (query.edit === "1") redirect(proxyHref(page, "edit"));
  const proxy = await readProxy(id);
  const { items, total } = await readApi<{ items: Profile[]; total: number }>(
    `/profiles?proxy_id=${encodeURIComponent(proxy.id)}&sort=name&limit=${pageSize}&offset=${(page - 1) * pageSize}`,
  );
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (page > pages) redirect(proxyHref(pages, query.dialog));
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
            <Link className={secondary} href={proxyHref(page, "edit")} replace scroll={false}>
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
      <section aria-labelledby="proxy-profiles-heading" className="space-y-4 rounded-2xl bg-white p-5 sm:p-6">
        <h2 id="proxy-profiles-heading" className="text-base font-semibold">Profiles ({total})</h2>
        {items.length ? (
          <ul className="divide-y divide-slate-100">
            {items.map((profile) => (
              <li key={profile.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                <Link href={profileHref(1, profile.id)} className="min-w-0 break-words font-medium hover:text-blue-700 hover:underline">
                  {profile.name}
                </Link>
                <BrowserStatus status={profile.browser_status} />
              </li>
            ))}
          </ul>
        ) : <p className="text-sm text-slate-600">No profiles assigned to this proxy</p>}
        {pages > 1 && (
          <nav aria-label="Profile pagination" className="flex flex-wrap items-center gap-3 text-sm">
            {page > 1 && <Link className={secondary} href={proxyHref(page - 1)} scroll={false}>Previous</Link>}
            <span>Page {page} of {pages}</span>
            {page < pages && <Link className={secondary} href={proxyHref(page + 1)} scroll={false}>Next</Link>}
          </nav>
        )}
      </section>
      {query.dialog === "edit" && <ProxyForm proxy={proxy} closeHref={proxyHref(page)} />}
    </div>
  );
}
