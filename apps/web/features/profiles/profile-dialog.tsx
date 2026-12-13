"use client";

import { useRouter } from "next/navigation";
import { useRef } from "react";
import type { Profile } from "./profile-models";
import type { Proxy } from "../proxies/proxy-models";
import type { ProfileSection } from "./profile-links";
import type { ProfileOptions } from "./profile-options";
import { RecordForm } from "./record-form";
import { WorkspaceModal } from "../shared/ui/workspace-modal";

/** Opens the profile form above the page that launched it. */
export function ProfileDialog({ profile, proxies, options, closeHref, listPage, returnToList, returnSection, listQuery }: {
  profile?: Profile;
  proxies: Proxy[];
  options: ProfileOptions;
  closeHref: string;
  listPage: number;
  returnToList?: boolean;
  listQuery?: string;
  returnSection?: ProfileSection;
}) {
  const content = useRef<HTMLDivElement>(null);
  const router = useRouter();

  /** Returns to the same section without interrupting an active save. */
  function close() {
    if (content.current?.querySelector('form[aria-busy="true"]')) return;
    router.replace(closeHref, { scroll: false });
  }

  return (
    <WorkspaceModal title={profile ? "Edit profile" : "Create profile"} open onClose={close}>
      <div ref={content}>
        <RecordForm profile={profile} proxies={proxies} options={options} onCancel={close} listPage={listPage} returnToList={returnToList} returnSection={returnSection} listQuery={listQuery} />
      </div>
    </WorkspaceModal>
  );
}
