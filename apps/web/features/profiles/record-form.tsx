"use client";

import { startTransition, useActionState } from "react";
import { ChoiceField, SearchChoiceField, TagsField } from "../shared/ui/form-fields";
import type { ProfileSection } from "./profile-links";
import type { ProfileOptions } from "./profile-options";
import { saveProfile } from "./profile-actions";
import { primary, secondary } from "../shared/ui/button-styles";
import { type Profile } from "./profile-models";
import { type Proxy } from "../proxies/proxy-models";

const fieldClass = "mt-1 block h-11 w-full rounded-xl border border-slate-200/80 bg-slate-100 px-3 py-0 text-sm focus-visible:outline-2 focus-visible:outline-blue-600";
const operatingSystems = [{ id: "windows", label: "Windows" }, { id: "macos", label: "macOS" }, { id: "linux", label: "Linux" }];
const automatic = { id: "automatic", label: "Automatic" };

/** Renders the create and edit fields in the profile dialog. */
export function RecordForm({ profile, proxies, options, onCancel, listPage, returnToList = false, returnSection = "overview", listQuery }: {
  profile?: Profile; proxies: Proxy[]; options: ProfileOptions; onCancel: () => void; listPage?: number; returnToList?: boolean; returnSection?: ProfileSection; listQuery?: string;
}) {
  const [error, submit, pending] = useActionState(saveProfile.bind(null, profile?.id ?? null, listPage, returnToList, returnSection, listQuery), null);

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        if (pending) return;
        const data = new FormData(event.currentTarget);
        startTransition(() => submit(data));
      }}
      aria-busy={pending}
      className="grid gap-x-4 gap-y-5 px-5 pt-5 sm:grid-cols-2 sm:px-6"
    >
      <label className="text-sm font-medium sm:col-span-2">Name
        <input className={fieldClass} name="name" autoFocus required maxLength={64} defaultValue={profile?.name} />
      </label>
      <ChoiceField name="os_type" label="Operating system" options={operatingSystems}
        value={profile?.os_type ?? "windows"} />
      <ChoiceField name="proxy_id" label="Proxy"
        options={[{ id: "none", label: "No proxy" }, ...proxies.map((item) => ({ id: item.id, label: item.name }))]}
        value={profile?.proxy_id ?? "none"} />
      <SearchChoiceField name="locale" label="Locale"
        options={[automatic, ...(options?.locales ?? [])]}
        value={profile?.locale ?? automatic.id} />
      <SearchChoiceField name="timezone" label="Time zone"
        options={[automatic, ...(options?.timezones ?? []).map((id) => ({ id, label: id }))]}
        value={profile?.timezone ?? automatic.id} />
      <TagsField initialTags={profile?.tags ?? []} />
      {error && <p role="alert" className="text-sm text-red-700 sm:col-span-2">{error}</p>}
      <div className="-mx-5 flex justify-end gap-2 bg-slate-50 px-5 py-4 sm:col-span-2 sm:-mx-6 sm:px-6">
        <button type="button" className={secondary} disabled={pending} onClick={onCancel}>Cancel</button>
        <button type="submit" className={primary} disabled={pending}>{pending ? "Saving…" : profile ? "Save changes" : "Create profile"}</button>
      </div>
    </form>
  );
}
