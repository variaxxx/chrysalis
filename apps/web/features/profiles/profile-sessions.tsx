import { ChevronLeft, ChevronRight } from "@gravity-ui/icons";
import Link from "next/link";
import { BrowserStatus } from "../viewer/browser-status-badge";
import { secondary } from "../shared/ui/button-styles";
import { profileHref } from "./profile-links";
import { SessionDetailsDialog } from "./session-details-dialog";

export type ProfileSession = {
  id: string;
  profile_name: string;
  status: string;
  requested_at: string;
  started_at: string | null;
  ended_at: string | null;
  end_reason: string | null;
  exit_code: number | null;
};

export type SessionPage = { items: ProfileSession[]; total: number };

const reasons: Record<string, string> = {
  user_stop: "Stopped by user",
  browser_closed: "Browser closed",
  start_failed: "Launch failed",
  worker_spawn_failed: "Browser process failed to start",
  proxy_unreachable: "Proxy unreachable",
  display_unavailable: "Display unavailable",
  process_crashed: "Browser process crashed",
  api_shutdown: "API shut down",
  api_restart: "API restarted",
};

const dates = new Intl.DateTimeFormat("en", { dateStyle: "medium", timeStyle: "short", timeZone: "UTC" });

/** Formats optional session timestamps in UTC. */
function formatTime(value: string | null) {
  return value ? dates.format(new Date(value)) : "—";
}

/** Displays an optional semantic timestamp. */
function SessionTime({ value }: { value: string | null }) {
  return value ? <time dateTime={value}>{formatTime(value)}</time> : "—";
}

/** Lists sessions in server order with timestamps and a link to session details. */
export function ProfileSessions({ data, page, pages, listPage, id }: {
  data: SessionPage; page: number; pages: number; listPage: number; id: string;
}) {
  /** Keeps profile list context while paging through sessions. */
  function href(next: number) {
    const url = new URL(profileHref(listPage, id, undefined, "sessions"), "http://localhost");
    if (next > 1) url.searchParams.set("sessionPage", String(next));
    return url.pathname + url.search;
  }

  return (
    <section className="rounded-2xl bg-white">
      {data.items.length ? (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[46rem] text-left text-sm">
            <thead className="bg-slate-100/80 text-slate-600">
              <tr>{["Profile", "Status", "Requested (UTC)", "Started (UTC)", "Ended (UTC)", "Reason", "Actions"].map((label) => (
                <th scope="col" key={label} className="px-4 py-3 text-xs font-medium first:rounded-tl-2xl last:rounded-tr-2xl">{label}</th>
              ))}</tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.map((session) => (
                <tr key={session.id} className="[&>td]:px-4 [&>td]:py-3">
                  <th scope="row" className="px-4 py-3 text-left font-semibold">{session.profile_name}</th>
                  <td><BrowserStatus status={session.status} /></td>
                  <td><SessionTime value={session.requested_at} /></td>
                  <td><SessionTime value={session.started_at} /></td>
                  <td><SessionTime value={session.ended_at} /></td>
                  <td>{session.end_reason ? reasons[session.end_reason] ?? session.end_reason : "—"}</td>
                  <td>
                    <SessionDetailsDialog profileName={session.profile_name} status={session.status} fields={[
                      ["Requested (UTC)", formatTime(session.requested_at)],
                      ["Started (UTC)", formatTime(session.started_at)],
                      ["Ended (UTC)", formatTime(session.ended_at)],
                      ["Reason", session.end_reason ? reasons[session.end_reason] ?? session.end_reason : "—"],
                      ["Exit code", session.exit_code ?? "—"],
                      ["Session ID", session.id],
                    ]} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : <p className="p-6 text-sm text-slate-600">No browser launches yet.</p>}
      {pages > 1 && (
        <nav aria-label="Session pages" className="flex flex-wrap items-center justify-end gap-3 px-4 py-3 text-sm">
          <span className="mr-auto text-slate-600">Page {page} of {pages}</span>
          {page > 1 && <Link className={secondary} href={href(page - 1)}><ChevronLeft className="size-4" aria-hidden="true" /> Previous</Link>}
          {page < pages && <Link className={secondary} href={href(page + 1)}>Next <ChevronRight className="size-4" aria-hidden="true" /></Link>}
        </nav>
      )}
    </section>
  );
}
