"use client";

import { Ellipsis, Play, Square, Pencil, PlugConnection } from "@gravity-ui/icons";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState, useTransition } from "react";
import { browserAction, checkProxy } from "./actions";
import { DeleteRecordButton } from "./delete-record-button";
import { primary, secondary, type ProxyCheck } from "./models";

/** Renders row commands and keeps errors next to the affected record. */
export function RowActions({ section, id, name, status, editHref, showMenu = true, prominent = false, alignEnd = false }: {
  section: "profiles" | "proxies"; id: string; name: string; status?: string; editHref?: string; showMenu?: boolean; prominent?: boolean; alignEnd?: boolean;
}) {
  const container = useRef<HTMLDivElement>(null);
  const pathname = usePathname();
  const router = useRouter();
  const [pending, start] = useTransition();
  const [error, setError] = useState<string | null>(null);
  const [check, setCheck] = useState<{ result: ProxyCheck; time: string } | null>(null);
  const active = status === "running" || status === "starting";
  const busy = active || status === "stopping";
  const Icon = active ? Square : Play;
  const label = section === "proxies" ? "Check"
    : status === "stopping" ? "Stopping"
    : active ? (prominent ? "Stop browser" : "Stop") : (prominent ? "Start browser" : "Start");
  const actionStyle = section === "profiles" && !busy ? primary : secondary;
  const buttonClass = prominent ? `${actionStyle} h-12 w-full gap-2.5 text-base!` : actionStyle;

  useEffect(() => {
    if (status !== "starting" && status !== "stopping") return;
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible" && container.current?.getClientRects().length) {
        router.refresh();
      }
    }, 2500);
    return () => window.clearInterval(timer);
  }, [router, status]);

  /** Dispatches the primary action for this row. */
  function run() {
    setError(null);
    start(async () => {
      if (section === "profiles") {
        setError(await browserAction(id, active ? "stop" : "start"));
      } else {
        const result = await checkProxy(id);
        if (typeof result === "string") setError(result);
        else setCheck({ result, time: new Date().toLocaleTimeString() });
      }
    });
  }

  return (
    <div ref={container} className="space-y-2">
      <div className={`flex items-start gap-2${alignEnd ? " justify-end" : ""}`}>
        <button type="button" className={buttonClass} disabled={pending || status === "stopping"} onClick={run}>
          {section === "profiles" ? <Icon className={prominent ? "size-5" : "size-4"} aria-hidden="true" /> : <PlugConnection className="size-4" aria-hidden="true" />}
          {label}
        </button>
        {showMenu && (
          <details className="relative">
            <summary className={`${secondary} cursor-pointer list-none`} aria-label={`Actions for ${name}`}>
              <Ellipsis className="size-5" aria-hidden="true" />
            </summary>
            <div className="absolute right-0 z-10 mt-1 min-w-36 rounded-lg bg-white p-1 shadow-lg">
              <Link href={editHref ?? `/${section}/${id}?edit=1`} replace={Boolean(editHref)} scroll={!editHref} onClick={(event) => event.currentTarget.closest("details")?.removeAttribute("open")} className="flex items-center gap-2 rounded-md p-2 hover:bg-slate-100">
                <Pencil className="size-4" aria-hidden="true" /> Edit
              </Link>
              <DeleteRecordButton section={section} id={id} name={name} disabled={pending || busy}
                inMenu returnPage={pathname === `/${section}/${id}` ? 1 : undefined} />
            </div>
          </details>
        )}
      </div>
      {error && <p role="alert" className="max-w-64 text-xs text-red-700">{error}</p>}
      {section === "proxies" && (
        <div role="status" className="max-w-64 text-xs text-slate-600">
          {pending ? "Checking…" : check ? (
            <>
              <p>{check.result.ok ? `${check.result.exit_ip ?? "IP unavailable"} · ${check.result.latency_ms} ms`
                : (check.result.error_code ?? "Check failed").replaceAll("_", " ")}</p>
              {check.result.ok && <p>{check.result.geo
                ? [check.result.geo.country_code, check.result.geo.timezone,
                  check.result.geo.latitude != null && check.result.geo.longitude != null
                    ? `${check.result.geo.latitude}, ${check.result.geo.longitude}` : null,
                  check.result.geo.source].filter(Boolean).join(" · ")
                : "Geography unknown"}</p>}
              <p>{check.time}</p>
            </>
          ) : "Not checked"}
        </div>
      )}
    </div>
  );
}
