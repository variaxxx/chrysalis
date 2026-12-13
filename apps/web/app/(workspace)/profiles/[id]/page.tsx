import { Clock, Globe, PlugConnection, Tag } from "@gravity-ui/icons";
import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { readApi } from "../../../../features/shared/api/api";
import { ProfileDialog } from "../../../../features/profiles/profile-dialog";
import { profileHref, profilePageNumber } from "../../../../features/profiles/profile-links";
import { readProfileOptions } from "../../../../features/profiles/profile-options";
import { findProfile } from "../../../../features/profiles/profile-record";
import type { Proxy } from "../../../../features/proxies/proxy-models";

const iconTile = "grid size-10 shrink-0 place-items-center rounded-xl bg-slate-100 text-slate-600";

/** Displays a profile overview and opens its editor as a dialog. */
export default async function ProfilePage({ params, searchParams }: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ dialog?: string; edit?: string; page?: string }>;
}) {
  const { id } = await params;
  const query = await searchParams;
  const page = profilePageNumber(query.page);
  if (id === "new") redirect(profileHref(page, undefined, "new"));
  if (query.edit === "1") redirect(profileHref(page, id, "edit"));

  const profile = await findProfile(id);
  if (!profile) notFound();
  const editing = query.dialog === "edit";
  const [proxies, options] = await Promise.all([
    editing || profile.proxy_id ? readApi<Proxy[]>("/proxies") : [],
    editing ? readProfileOptions() : undefined,
  ]);
  const assigned = proxies.find((proxy) => proxy.id === profile.proxy_id);
  return (
    <>
      <section aria-labelledby="profile-settings-title" className="space-y-5 rounded-2xl bg-white p-5 sm:p-6">
        <h2 id="profile-settings-title" className="text-base font-semibold">Profile settings</h2>
        <dl className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          <div className="flex min-w-0 items-start gap-3">
            <Globe className={`${iconTile} p-2.5`} aria-hidden="true" />
            <div className="min-w-0">
              <dt className="text-sm text-slate-600">Locale</dt>
              <dd className="mt-0.5 break-words text-sm font-medium">{profile.locale ?? "Automatic"}</dd>
            </div>
          </div>
          <div className="flex min-w-0 items-start gap-3">
            <Clock className={`${iconTile} p-2.5`} aria-hidden="true" />
            <div className="min-w-0">
              <dt className="text-sm text-slate-600">Time zone</dt>
              <dd className="mt-0.5 break-words text-sm font-medium">{profile.timezone ?? "Automatic"}</dd>
            </div>
          </div>
          <div className="flex min-w-0 items-start gap-3">
            <PlugConnection className={`${iconTile} p-2.5`} aria-hidden="true" />
            <div className="min-w-0">
              <dt className="text-sm text-slate-600">Proxy</dt>
              <dd className="mt-0.5 break-words text-sm font-medium">
                {assigned ? (
                  <Link href={`/proxies/${encodeURIComponent(assigned.id)}`} className="text-blue-700 hover:underline">{assigned.name}</Link>
                ) : profile.proxy_id ? "Unavailable" : "No proxy"}
              </dd>
            </div>
          </div>
        </dl>

        <div className="flex min-w-0 items-start gap-3">
          <Tag className={`${iconTile} p-2.5`} aria-hidden="true" />
          <div className="min-w-0">
            <h3 className="text-sm text-slate-600">Tags</h3>
            {profile.tags.length ? (
              <ul className="mt-1 flex flex-wrap gap-1.5">
                {profile.tags.map((tag) => (
                  <li key={tag} className="max-w-full break-words rounded-md bg-slate-100 px-2 py-1 text-xs font-medium text-slate-700">{tag}</li>
                ))}
              </ul>
            ) : <p className="mt-0.5 text-sm font-medium">No tags</p>}
          </div>
        </div>
      </section>
      {options && <ProfileDialog profile={profile} proxies={proxies} options={options} closeHref={profileHref(page, id)} listPage={page} />}
    </>
  );
}
