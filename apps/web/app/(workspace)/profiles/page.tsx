import { listQuery, withListQuery, type ListField, type SearchParams } from "../../../features/shared/list-query";
import { ListControls, ListQueryProvider, ResetListFilters, ListSortButton, ListTableHeader } from "../../../features/shared/ui/list-controls";
import { ChevronLeft, ChevronRight, Display, Plus } from "@gravity-ui/icons";
import Link from "next/link";
import { redirect } from "next/navigation";
import { BrowserStatus } from "../../../features/viewer/browser-status-badge";
import { readApi } from "../../../features/shared/api/api";
import { ImportZip } from "../../../features/profiles/import-zip";
import { primary, secondary } from "../../../features/shared/ui/button-styles";
import { type Profile } from "../../../features/profiles/profile-models";
import { type Proxy } from "../../../features/proxies/proxy-models";
import { readProfileOptions } from "../../../features/profiles/profile-options";
import { ProfileDialog } from "../../../features/profiles/profile-dialog";
import {
  profileHref,
  profilePageNumber,
} from "../../../features/profiles/profile-links";
import { RowActions } from "../../../features/profiles/row-actions";

const pageSize = 25;
const columns = [
  { label: "Name", field: "name" },
  { label: "OS" },
  { label: "Tags" },
  { label: "Proxy" },
  { label: "Status" },
  { label: "Last launch (UTC)", field: "last_launched_at" },
  { label: "Actions" },
];
const dates = new Intl.DateTimeFormat("en", {
  dateStyle: "medium",
  timeStyle: "short",
  timeZone: "UTC",
});
const profileLink =
  "font-semibold text-slate-900 hover:text-blue-700 after:absolute after:inset-0 after:content-[''] focus-visible:outline-none focus-visible:after:outline-2 focus-visible:after:-outline-offset-2 focus-visible:after:outline-blue-600";
const rowControls = "relative z-10 ml-auto w-fit has-[details[open]]:z-20";

/** Lists the profiles and opens create or edit above the same page. */
export default async function ProfilesPage({
  searchParams,
}: {
  searchParams: Promise<SearchParams>;
}) {
  const query = await searchParams;
  const { tags } = await readApi<{ tags: string[] }>("/profiles/tags");
  const fields: ListField[] = [
    { name: "os_type", label: "OS", options: [
      { value: "windows", label: "Windows" }, { value: "macos", label: "macOS" }, { value: "linux", label: "Linux" },
    ] },
    { name: "tag", label: "Tag", options: tags.map((tag) => ({ value: tag, label: tag })) },
  ];
  const filters = listQuery(query, fields, ["created_at", "name", "last_launched_at"]);
  const filtered = ["q", "os_type", "tag"].some((key) => filters.has(key));
  const page = profilePageNumber(typeof query.page === "string" ? query.page : undefined);
  const dialog = typeof query.dialog === "string" ? query.dialog : undefined;
  /** Builds a list URL without dropping the active filters. */
  const listHref = (target: number, modal?: string) =>
    withListQuery(profileHref(target, undefined, modal), filters);
  const { items, total } = await readApi<{ items: Profile[]; total: number }>(
    withListQuery(`/profiles?limit=${pageSize}&offset=${(page - 1) * pageSize}`, filters),
  );
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (page > pages) redirect(listHref(pages, dialog));
  const editing = items.find((item) => item.id === dialog);
  const showDialog = dialog === "new" || Boolean(editing);
  const proxies = showDialog
    ? await readApi<Proxy[]>("/proxies")
    : items.some((item) => item.proxy_id)
      ? await readApi<Proxy[]>("/proxies").catch(() => [])
      : [];
  const options = showDialog ? await readProfileOptions() : undefined;
  const proxyNames = new Map(proxies.map((proxy) => [proxy.id, proxy.name]));
  const rows = items.map((profile) => ({
    ...profile,
    os:
      { windows: "Windows", macos: "macOS", linux: "Linux" }[profile.os_type] ??
      profile.os_type,
    proxy: profile.proxy_id
      ? (proxyNames.get(profile.proxy_id) ?? "Unavailable")
      : "No proxy",
    lastLaunch: profile.last_launched_at
      ? dates.format(new Date(profile.last_launched_at))
      : "Never launched",
    href: profileHref(page, profile.id),
    editHref: listHref(page, profile.id),
  }));
  const createHref = listHref(page, "new");

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-x-6 gap-y-4">
        <div className="flex items-center gap-3">
          <h1 className="text-3xl font-semibold">Profiles</h1>
          <span
            className="rounded-full bg-slate-200/70 px-2.5 py-0.5 text-sm font-medium tabular-nums text-slate-700"
            aria-label={`${total} profiles`}
          >
            {total}
          </span>
        </div>
        <div className="flex flex-wrap gap-2">
          <ImportZip />
          <Link className={primary} href={createHref} replace scroll={false}>
            <Plus className="size-4" aria-hidden="true" /> Create profile
          </Link>
        </div>
      </header>

      <ListQueryProvider path="/profiles" fields={fields} query={filters.toString()} defaultSort="created_at">
        <ListControls name="profiles" />

        <section
          aria-label="Browser profiles"
          className="xl:rounded-2xl xl:bg-white"
        >
          {rows.length ? (
            <>
              <table className="hidden w-full table-fixed rounded-2xl text-left text-sm xl:table">
                <colgroup>
                  <col className="w-[18%]" />
                  <col className="w-[8%]" />
                  <col className="w-[12%]" />
                  <col className="w-[14%]" />
                  <col className="w-[12%]" />
                  <col className="w-[16%]" />
                  <col className="w-[20%]" />
                </colgroup>
                <thead className="bg-slate-100/80 text-slate-600">
                  <tr>
                    {columns.map((column) => (
                      <ListTableHeader
                        key={column.label}
                        label={column.label}
                        field={column.field}
                        className="px-3 py-2 text-xs font-medium first:rounded-tl-2xl first:pl-5 last:rounded-tr-2xl last:pr-5 last:text-right"
                      />
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {rows.map((profile) => (
                    <tr
                      key={profile.id}
                      className="relative [&>*]:transition-colors hover:[&>*]:bg-slate-50 last:[&>:first-child]:rounded-bl-2xl last:[&>:last-child]:rounded-br-2xl [&>td]:px-3 [&>td]:py-3"
                    >
                      <th scope="row" className="break-words py-3 pr-3 pl-5">
                        <Link href={profile.href} className={profileLink}>
                          {profile.name}
                        </Link>
                      </th>
                      <td>{profile.os}</td>
                      <td className="break-words text-slate-600">
                        {profile.tags.join(", ") || "—"}
                      </td>
                      <td className="break-words text-slate-600">
                        {profile.proxy}
                      </td>
                      <td>
                        <BrowserStatus status={profile.browser_status} />
                      </td>
                      <td className="text-slate-600 tabular-nums">
                        {profile.lastLaunch}
                      </td>
                      <td className="pr-5!">
                        <div className={rowControls}>
                          <RowActions
                            id={profile.id}
                            name={profile.name}
                            status={profile.browser_status}
                            editHref={profile.editHref}
                            listPage={page}
                            query={filters.toString()}
                            alignEnd
                          />
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <div role="group" aria-label="Profile sorting"
                className="mb-3 flex flex-wrap items-center gap-x-4 rounded-lg bg-slate-100 px-3 text-xs font-medium text-slate-600 xl:hidden">
                <ListSortButton field="name" label="Name" />
                <ListSortButton field="last_launched_at" label="Last launch" />
              </div>
              <ul className="grid gap-3 md:grid-cols-2 xl:hidden">
                {rows.map((profile) => (
                  <li
                    key={profile.id}
                    className="relative flex min-w-0 flex-col gap-4 rounded-2xl bg-white p-4 border border-slate-200/80 transition-colors hover:border-slate-400 sm:p-5"
                  >
                    <div className="flex min-w-0 items-start justify-between gap-3">
                      <div className="min-w-0">
                        <Link
                          href={profile.href}
                          className={`${profileLink} block break-words leading-6 after:rounded-2xl`}
                        >
                          {profile.name}
                        </Link>
                        <p className="mt-1 text-xs text-slate-600">
                          {profile.os} <span aria-hidden="true">·</span>{" "}
                          {profile.lastLaunch}
                          {profile.last_launched_at ? " UTC" : ""}
                        </p>
                      </div>
                      <BrowserStatus status={profile.browser_status} />
                    </div>
                    <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1 text-sm">
                      <span className="text-xs text-slate-600">Proxy</span>
                      <span className="min-w-0 break-words font-medium text-slate-800">
                        {profile.proxy}
                      </span>
                    </div>
                    {profile.tags.length > 0 && (
                      <ul aria-label="Tags" className="flex flex-wrap gap-1.5">
                        {profile.tags.map((tag) => (
                          <li
                            key={tag}
                            className="max-w-full break-words rounded-md bg-slate-100 px-2 py-1 text-xs text-slate-700"
                          >
                            {tag}
                          </li>
                        ))}
                      </ul>
                    )}
                    <div className={`${rowControls} mt-auto`}>
                      <RowActions
                        id={profile.id}
                        name={profile.name}
                        status={profile.browser_status}
                        editHref={profile.editHref}
                            listPage={page}
                            query={filters.toString()}
                        alignEnd
                      />
                    </div>
                  </li>
                ))}
              </ul>
            </>
          ) : (
            <div className="grid justify-items-center gap-4 rounded-2xl bg-white px-5 py-12 text-center sm:py-16">
              <Display className="size-9 text-slate-400" aria-hidden="true" />
              <h2 className="text-lg font-semibold">{filtered ? "No matching profiles" : "No profiles yet"}</h2>
              {filtered ? <ResetListFilters /> : (
              <Link className={primary} href={createHref} replace scroll={false}>
                <Plus className="size-4" aria-hidden="true" /> Create profile
              </Link>
              )}
            </div>
          )}
          {pages > 1 && (
            <nav
              aria-label="Profile pages"
              className="flex flex-wrap items-center justify-end gap-3 px-4 py-3 text-sm sm:px-5"
            >
              <span className="mr-auto text-slate-600 tabular-nums">
                Page {page} of {pages}
              </span>
              {page > 1 && (
                <Link className={secondary} href={listHref(page - 1)}>
                  <ChevronLeft className="size-4" aria-hidden="true" /> Previous
                </Link>
              )}
              {page < pages && (
                <Link className={secondary} href={listHref(page + 1)}>
                  Next <ChevronRight className="size-4" aria-hidden="true" />
                </Link>
              )}
            </nav>
          )}
        </section>
      </ListQueryProvider>

      {options && (
        <ProfileDialog
          key={dialog}
          profile={editing}
          proxies={proxies}
          options={options}
          closeHref={listHref(page)}
          listQuery={filters.toString()}
          listPage={page}
          returnToList
        />
      )}
    </div>
  );
}
