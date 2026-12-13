import { notFound } from "next/navigation";
import type { ReactNode } from "react";
import { readBrowserStatus } from "../../../../features/viewer/browser-status";
import { ProfileNavigation } from "../../../../features/profiles/profile-navigation";
import { findProfile, isProfileId } from "../../../../features/profiles/profile-record";

/** Keeps the current profile frame in place while navigating its child routes. */
export default async function ProfileLayout({ params, children }: {
  params: Promise<{ id: string }>; children: ReactNode;
}) {
  const { id } = await params;
  if (id === "new") return children;
  if (!isProfileId(id)) notFound();

  const profile = await findProfile(id);
  if (!profile) return children;

  const browser = profile.browser_status === "running" ? await readBrowserStatus(id).catch(() => null) : null;
  const canView = Boolean(browser?.stream_url && browser.connection_url);
  return <ProfileNavigation profile={profile} canView={canView}>{children}</ProfileNavigation>;
}
