import { notFound, redirect } from "next/navigation";
import { findApi, readApi } from "../../../../../features/workspace/api";
import type { Proxy } from "../../../../../features/workspace/models";
import { ProfileData } from "../../../../../features/workspace/profile-data";
import { ProfileDialog } from "../../../../../features/workspace/profile-dialog";
import { ProfileFingerprint, type FingerprintSummary } from "../../../../../features/workspace/profile-fingerprint";
import { isProfileSection, profileHref, profilePageNumber } from "../../../../../features/workspace/profile-links";
import { ProfileBreadcrumb } from "../../../../../features/workspace/profile-navigation";
import { readProfileOptions } from "../../../../../features/workspace/profile-options";
import { findProfile } from "../../../../../features/workspace/profile-record";
import { ProfileSessions, type SessionPage } from "../../../../../features/workspace/profile-sessions";

const sessionPageSize = 25;
const titles = { sessions: "Sessions", fingerprint: "Fingerprint", data: "Data" };

/** Renders only the active section, with a standalone heading for archived history. */
export default async function ProfileSectionPage({ params, searchParams }: {
  params: Promise<{ id: string; section: string }>;
  searchParams: Promise<{ page?: string; sessionPage?: string; transferError?: string; dialog?: string }>;
}) {
  const { id, section } = await params;
  if (!isProfileSection(section) || section === "overview") notFound();

  const query = await searchParams;
  const page = profilePageNumber(query.page);
  const sessionPage = profilePageNumber(query.sessionPage);
  const base = `/profiles/${encodeURIComponent(id)}`;

  const [profile, sessions, fingerprint] = await Promise.all([
    findProfile(id),
    section === "sessions"
      ? findApi<SessionPage>(`${base}/sessions?limit=${sessionPageSize}&offset=${(sessionPage - 1) * sessionPageSize}`)
      : null,
    section === "fingerprint" ? readApi<{ fingerprint: FingerprintSummary | null }>(`${base}/fingerprint`) : null,
  ]);

  if (section === "sessions" ? !sessions : !profile) notFound();
  const pages = Math.max(1, Math.ceil((sessions?.total ?? 0) / sessionPageSize));
  const sectionHref = profileHref(page, id, undefined, section);
  if (sessions && sessionPage > pages) {
    redirect(pages > 1 ? `${sectionHref}${page > 1 ? "&" : "?"}sessionPage=${pages}` : sectionHref);
  }

  const name = profile?.name ?? sessions?.items[0]?.profile_name ?? "Deleted profile";
  const active = Boolean(profile?.current_session_id)
    || ["starting", "running", "stopping"].includes(profile?.browser_status ?? "");
  const [proxies, options] = profile && query.dialog === "edit"
    ? await Promise.all([readApi<Proxy[]>("/proxies"), readProfileOptions()])
    : [[], null];

  return (
    <section aria-labelledby="profile-section-title" className={profile ? "space-y-4" : "mx-auto max-w-6xl space-y-4"}>
      {!profile && <ProfileBreadcrumb page={page} name={name} />}
      <h2 id="profile-section-title" className="text-xl font-semibold tracking-tight">{titles[section]}</h2>
      {!profile && <p className="text-sm text-slate-600">This profile has been deleted.</p>}

      {sessions && <ProfileSessions data={sessions} page={sessionPage} pages={pages} listPage={page} id={id} />}
      {fingerprint && <ProfileFingerprint fingerprint={fingerprint.fingerprint} id={id} disabled={active} />}
      {section === "data" && <ProfileData id={id} page={page} disabled={active} transferError={query.transferError} />}
      {profile && options && <ProfileDialog profile={profile} proxies={proxies} options={options} closeHref={sectionHref}
        listPage={page} returnSection={section} />}
    </section>
  );
}
