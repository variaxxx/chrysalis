import type { ReactNode } from "react";
import { ProfileNavigation } from "../../../../features/workspace/profile-navigation";
import { findProfile } from "../../../../features/workspace/profile-record";

/** Keeps the current profile frame in place while navigating its child routes. */
export default async function ProfileLayout({ params, children }: {
  params: Promise<{ id: string }>; children: ReactNode;
}) {
  const { id } = await params;
  if (id === "new") return children;

  const profile = await findProfile(id);
  return profile ? <ProfileNavigation profile={profile}>{children}</ProfileNavigation> : children;
}
