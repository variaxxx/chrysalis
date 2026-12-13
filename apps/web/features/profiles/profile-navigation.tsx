"use client";

import { ChevronRight, Clock, Database, Display, Fingerprint, Pencil } from "@gravity-ui/icons";
import Link from "next/link";
import { useSearchParams, useSelectedLayoutSegment } from "next/navigation";
import type { ReactNode } from "react";
import { BrowserStatus } from "../viewer/browser-status-badge";
import { ProfileDeleteButton } from "./profile-delete-button";
import { primary, secondary } from "../shared/ui/button-styles";
import { type Profile } from "./profile-models";
import { isProfileSection, profileHref, profilePageNumber, profileViewerHref } from "./profile-links";
import { RowActions } from "./row-actions";

const profileSections = [
  { key: "overview", label: "Overview", icon: Display },
  { key: "sessions", label: "Sessions", icon: Clock },
  { key: "fingerprint", label: "Fingerprint", icon: Fingerprint },
  { key: "data", label: "Data", icon: Database },
] as const;
const dates = new Intl.DateTimeFormat("en", { dateStyle: "medium", timeStyle: "short", timeZone: "UTC" });

/** Links back to the registry without losing the source page. */
export function ProfileBreadcrumb({ page, name }: { page: number; name: string }) {
  return (
    <nav aria-label="Breadcrumb" className="text-sm">
      <ol className="flex min-w-0 items-center gap-2">
        <li><Link href={profileHref(page)} className="font-medium text-slate-600 hover:text-blue-700 hover:underline">Profiles</Link></li>
        <li aria-hidden="true"><ChevronRight className="size-4 text-slate-400" /></li>
        <li aria-current="page" className="truncate font-medium">{name}</li>
      </ol>
    </nav>
  );
}

/** Keeps the profile header, browser controls and tabs mounted across sections. */
export function ProfileNavigation({ profile, canView, children }: { profile: Profile; canView: boolean; children: ReactNode }) {
  const segment = useSelectedLayoutSegment();
  const section = isProfileSection(segment) ? segment : "overview";
  const page = profilePageNumber(useSearchParams().get("page") ?? undefined);
  const os = { windows: "Windows", macos: "macOS", linux: "Linux" }[profile.os_type] ?? profile.os_type;
  const active = Boolean(profile.current_session_id) || ["starting", "running", "stopping"].includes(profile.browser_status);

  return (
    <div className="mx-auto max-w-6xl">
      <div className="space-y-4 pb-5">
        <ProfileBreadcrumb page={page} name={profile.name} />
        <header className="grid gap-4 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
          <div className="flex min-w-0 flex-col items-start justify-between gap-6 rounded-2xl bg-white p-5 sm:p-6">
            <div className="min-w-0">
              <h1 className="break-words text-2xl font-semibold sm:text-3xl">{profile.name}</h1>
              <p className="mt-1 text-sm text-slate-600">{os} <span aria-hidden="true">·</span> <span className="capitalize">{profile.engine}</span></p>
            </div>
            <div className="flex flex-wrap items-start gap-2">
              <Link className={secondary} href={profileHref(page, profile.id, "edit", section)} replace scroll={false}>
                <Pencil className="size-4" aria-hidden="true" /> Edit profile
              </Link>
              <ProfileDeleteButton id={profile.id} name={profile.name} returnPage={page} disabled={active} />
            </div>
          </div>
          <section aria-labelledby="profile-browser-heading"
            className="flex min-w-0 flex-col gap-3 rounded-2xl bg-white p-5 sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 id="profile-browser-heading" className="text-base font-semibold">Browser</h2>
              <BrowserStatus status={profile.browser_status} />
            </div>
            <p className="text-sm text-slate-600">
              {profile.last_launched_at ? (
                <>Last launch: <time dateTime={profile.last_launched_at}>{dates.format(new Date(profile.last_launched_at))} UTC</time></>
              ) : "Never launched"}
            </p>
            <div className="mt-auto space-y-2">
              {canView && (
                <Link href={profileViewerHref(page, profile.id, section)} className={`${primary} h-12 w-full text-base!`}>
                  <Display className="size-5" aria-hidden="true" /> Open browser
                </Link>
              )}
              <RowActions id={profile.id} name={profile.name} status={profile.browser_status} showMenu={false} prominent />
            </div>
          </section>
        </header>
        <nav aria-label="Profile sections" className="flex gap-1 overflow-x-auto py-1">
          {profileSections.map(({ key, label, icon: Icon }) => (
            <Link key={key} href={profileHref(page, profile.id, undefined, key)} aria-current={section === key ? "page" : undefined} scroll={false}
              className="flex min-h-10 shrink-0 items-center gap-2 rounded-lg px-3 text-sm font-medium text-slate-600 motion-safe:transition-colors motion-safe:duration-200 hover:bg-white hover:text-slate-900 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-blue-600 aria-[current=page]:bg-white aria-[current=page]:text-blue-800">
              <Icon className="size-4" aria-hidden="true" /> {label}
            </Link>
          ))}
        </nav>
      </div>
      {children}
    </div>
  );
}
