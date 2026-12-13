"use client";

import { Ellipsis, Play, Square, Pencil } from "@gravity-ui/icons";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, useTransition } from "react";
import { browserAction } from "../viewer/actions";
import { ProfileDeleteButton } from "./profile-delete-button";
import { primary, secondary } from "../shared/ui/button-styles";

/** Renders row commands and keeps errors next to the affected record. */
export function RowActions({ id, name, status, editHref, showMenu = true, prominent = false, alignEnd = false, listPage, query }: {
  id: string; name: string; status?: string; editHref?: string; showMenu?: boolean; prominent?: boolean; alignEnd?: boolean; listPage?: number; query?: string;
}) {
  const container = useRef<HTMLDivElement>(null);
  const router = useRouter();
  const [pending, start] = useTransition();
  const [error, setError] = useState<string | null>(null);
  const active = status === "running" || status === "starting";
  const busy = active || status === "stopping";
  const Icon = active ? Square : Play;
  const label = status === "stopping" ? "Stopping"
    : active ? (prominent ? "Stop browser" : "Stop") : (prominent ? "Start browser" : "Start");
  const actionStyle = !busy ? primary : secondary;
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
      setError(await browserAction(id, active ? "stop" : "start"));
    });
  }

  return (
    <div ref={container} className="space-y-2">
      <div className={`flex items-start gap-2${alignEnd ? " justify-end" : ""}`}>
        <button type="button" className={buttonClass} disabled={pending || status === "stopping"} onClick={run}>
          <Icon className={prominent ? "size-5" : "size-4"} aria-hidden="true" />
          {label}
        </button>
        {showMenu && (
          <details className="relative">
            <summary className={`${secondary} cursor-pointer list-none`} aria-label={`Actions for ${name}`}>
              <Ellipsis className="size-5" aria-hidden="true" />
            </summary>
            <div className="absolute right-0 z-10 mt-1 min-w-36 rounded-lg bg-white p-1 shadow-lg">
              <Link href={editHref ?? `/profiles/${id}?edit=1`} replace={Boolean(editHref)} scroll={!editHref} onClick={(event) => event.currentTarget.closest("details")?.removeAttribute("open")} className="flex items-center gap-2 rounded-md p-2 hover:bg-slate-100">
                <Pencil className="size-4" aria-hidden="true" /> Edit
              </Link>
              <ProfileDeleteButton id={id} name={name} returnPage={listPage} query={query} disabled={pending || busy} inMenu />
            </div>
          </details>
        )}
      </div>
      {error && <p role="alert" className="max-w-64 text-xs text-red-700">{error}</p>}
    </div>
  );
}
