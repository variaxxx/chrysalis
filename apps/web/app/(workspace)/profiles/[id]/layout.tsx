import { notFound } from "next/navigation";
import { Suspense, type ReactNode } from "react";
import { DetailSkeleton } from "../../../../features/shared/ui/page-skeletons";
import { readBrowserStatus } from "../../../../features/viewer/browser-status";
import { ProfileNavigation } from "../../../../features/profiles/profile-navigation";
import { findProfile, isProfileId } from "../../../../features/profiles/profile-record";

type ProfileLayoutProps = { params: Promise<{ id: string }>; children: ReactNode };

/** Shows the profile frame placeholder before the profile data resolves. */
export default function ProfileLayout(props: ProfileLayoutProps) {
  return (
    <Suspense fallback={<DetailSkeleton profile />}>
      <ProfileFrame {...props} />
    </Suspense>
  );
}

/** Keeps the current profile frame in place while navigating its child routes. */
async function ProfileFrame({ params, children }: ProfileLayoutProps) {
  const { id } = await params;
  if (id === "new") return children;
  if (!isProfileId(id)) notFound();

  const profile = await findProfile(id);
  if (!profile) return children;

  const browser = profile.browser_status === "running" ? await readBrowserStatus(id).catch(() => null) : null;
  const canView = Boolean(browser?.stream_url && browser.connection_url);
  return <ProfileNavigation profile={profile} canView={canView}>{children}</ProfileNavigation>;
}
