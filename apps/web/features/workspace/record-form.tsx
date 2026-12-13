"use client";

import Link from "next/link";
import { startTransition, useActionState, useState } from "react";
import { ChoiceField, SearchChoiceField, TagsField } from "./form-fields";
import type { ProfileSection } from "./profile-links";
import type { ProfileOptions } from "./profile-options";
import { saveRecord } from "./actions";
import { primary, secondary, type Profile, type Proxy } from "./models";

const fieldClass = "mt-1 block h-11 w-full rounded-xl bg-slate-100 px-3 py-0 text-sm focus-visible:outline-2 focus-visible:outline-blue-600";
const protocols = ["http", "https", "socks4", "socks4a", "socks5", "socks5h"].map((id) => ({ id, label: id.toUpperCase() }));
const operatingSystems = [{ id: "windows", label: "Windows" }, { id: "macos", label: "macOS" }, { id: "linux", label: "Linux" }];
const automatic = { id: "automatic", label: "Automatic" };

/** Renders the create and edit fields for one workspace resource. */
export function RecordForm({ section, profile, proxy, proxies = [], options, onCancel, listPage, returnToList = false, returnSection = "overview" }: {
  section: "profiles" | "proxies"; profile?: Profile; proxy?: Proxy; proxies?: Proxy[]; options?: ProfileOptions; onCancel?: () => void; listPage?: number; returnToList?: boolean; returnSection?: ProfileSection;
}) {
  const record = profile ?? proxy;
  const [error, submit, pending] = useActionState(saveRecord.bind(null, section, record?.id ?? null, listPage, returnToList, returnSection), null);
  const [protocol, setProtocol] = useState(proxy?.protocol ?? "http");
  const socks4 = protocol === "socks4" || protocol === "socks4a";
  const profileForm = section === "profiles";

  return (
    <form
      action={onCancel ? undefined : submit}
      onSubmit={onCancel ? (event) => {
        event.preventDefault();
        if (pending) return;
        const data = new FormData(event.currentTarget);
        startTransition(() => submit(data));
      } : undefined}
      aria-busy={pending}
      className={onCancel
        ? "grid gap-x-4 gap-y-5 px-5 pt-5 sm:grid-cols-2 sm:px-6"
        : "grid max-w-2xl gap-5 rounded-2xl bg-white p-5 sm:grid-cols-2 sm:p-6"}
    >
      <label className={onCancel ? "text-sm font-medium sm:col-span-2" : "text-sm font-medium"}>Name
        <input className={fieldClass} name="name" autoFocus={Boolean(onCancel)} required maxLength={profileForm ? 64 : 128} defaultValue={record?.name} />
      </label>
      {profileForm ? (
        <>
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
        </>
      ) : (
        <>
          <ChoiceField name="protocol" label="Protocol" options={protocols} value={protocol} onChange={setProtocol} />
          <label className="text-sm font-medium">Host
            <input className={fieldClass} name="host" required defaultValue={proxy?.host} />
          </label>
          <label className="text-sm font-medium">Port
            <input className={fieldClass} type="number" name="port" min="1" max="65535" required defaultValue={proxy?.port} />
          </label>
          {socks4 ? (
            <label key="user-id" className="text-sm font-medium">User ID
              <input className={fieldClass} name="user_id" defaultValue={proxy?.user_id ?? ""} />
            </label>
          ) : (
            <>
              <label key="username" className="text-sm font-medium">Username
                <input className={fieldClass} name="username" defaultValue={proxy?.username ?? ""} />
              </label>
              <label className="text-sm font-medium">Password
                <input className={fieldClass} type="password" name="password" autoComplete="new-password" />
              </label>
              {proxy?.has_password && <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="clear_password" /> Clear saved password</label>}
            </>
          )}
        </>
      )}
      {error && <p role="alert" className="text-sm text-red-700 sm:col-span-2">{error}</p>}
      <div className={onCancel
        ? "-mx-5 flex justify-end gap-2 bg-slate-50 px-5 py-4 sm:col-span-2 sm:-mx-6 sm:px-6"
        : "flex gap-2 sm:col-span-2"}>
        {onCancel
          ? <button type="button" className={secondary} disabled={pending} onClick={onCancel}>Cancel</button>
          : <Link className={secondary} href={`/${section}${record ? `/${record.id}` : ""}`}>Cancel</Link>}
        <button type="submit" className={primary} disabled={pending}>{pending ? "Saving…" : record ? "Save changes" : profileForm ? "Create profile" : "Save"}</button>
      </div>
    </form>
  );
}
