import { notFound } from "next/navigation";
import { BrowserViewer } from "../../../../features/viewer/browser-viewer";
import { isProfileSection, profileHref, profilePageNumber } from "../../../../features/workspace/profile-links";
import { findProfile } from "../../../../features/workspace/profile-record";

/** Opens the browser viewer outside the profile navigation layout. */
export default async function BrowserViewerPage({ params, searchParams }: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ page?: string; from?: string }>;
}) {
  const { id } = await params;
  const [profile, query] = await Promise.all([findProfile(id), searchParams]);
  if (!profile) notFound();

  const section = isProfileSection(query.from) ? query.from : "overview";
  const returnHref = profileHref(profilePageNumber(query.page), profile.id, undefined, section);
  return <BrowserViewer id={profile.id} name={profile.name} initialStatus={profile.browser_status} returnHref={returnHref} />;
}
