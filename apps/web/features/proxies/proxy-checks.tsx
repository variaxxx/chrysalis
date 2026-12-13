"use client";

import { PlugConnection } from "@gravity-ui/icons";
import { createContext, startTransition, useContext, useState, type ReactNode } from "react";
import { checkProxy } from "./proxy-actions";
import { secondary } from "../shared/ui/button-styles";
import { type ProxyCheck } from "./proxy-models";

type CheckState = { pending: true } | { pending: false; result: ProxyCheck | string; time: Date };
type Checks = Record<string, CheckState | undefined>;

const ProxyChecks = createContext<{
  checks: Checks;
  run: (id: string) => void;
  clear: (id: string) => void;
} | null>(null);

const checkErrors: Record<string, string> = {
  timeout: "The connection timed out.",
  proxy_unreachable: "The proxy could not be reached.",
  invalid_response: "The proxy returned an invalid response.",
};

/** Shares in-memory check results across the proxy routes. */
export function ProxyChecksProvider({ children }: { children: ReactNode }) {
  const [checks, setChecks] = useState<Checks>({});

  /** Updates only the check that is still current for this proxy. */
  function run(id: string) {
    if (checks[id]?.pending) return;
    const pending = { pending: true } as const;
    setChecks((current) => ({ ...current, [id]: pending }));

    startTransition(async () => {
      const result = await checkProxy(id);
      const time = new Date();
      setChecks((current) => current[id] === pending
        ? { ...current, [id]: { pending: false, result, time } }
        : current);
    });
  }

  /** Drops the previous result when the saved settings change. */
  function clear(id: string) {
    setChecks((current) => {
      const updated = { ...current };
      delete updated[id];
      return updated;
    });
  }

  return <ProxyChecks.Provider value={{ checks, run, clear }}>{children}</ProxyChecks.Provider>;
}

/** Reads the check state for controls in the list and the detail page. */
export function useProxyChecks() {
  const context = useContext(ProxyChecks);
  if (!context) throw new Error("ProxyChecksProvider is missing");
  return context;
}

/** Checks the saved settings and prevents overlapping checks for this proxy. */
export function ProxyCheckButton({ id, prominent = false }: { id: string; prominent?: boolean }) {
  const { checks, run } = useProxyChecks();
  const pending = checks[id]?.pending;
  return (
    <button type="button" className={`${secondary}${prominent ? " mt-auto h-12 w-full text-base!" : ""}`}
      disabled={pending} onClick={() => run(id)}>
      <PlugConnection className="size-4" aria-hidden="true" />
      {pending ? "Checking…" : "Check"}
    </button>
  );
}

/** Displays reachability and available GeoIP data with the local check time. */
export function ProxyCheckStatus({ id, hideEmpty = false }: { id: string; hideEmpty?: boolean }) {
  const { checks } = useProxyChecks();
  const check = checks[id];
  if (!check && hideEmpty) return null;
  const result = check && !check.pending ? check.result : undefined;
  const success = typeof result === "object" && result.ok;
  const geo = success && result.geo_status === "resolved" ? result.geo : null;

  return (
    <div role="status" className="space-y-1 break-words text-sm text-slate-600">
      {!check ? <p>Not checked</p> : check.pending ? <p>Checking connection…</p> : (
        <>
          {success ? (
            <>
              <p className="font-medium text-emerald-700">Reachable</p>
              <p>{result.exit_ip ?? "IP unavailable"} <span aria-hidden="true">·</span> {result.latency_ms} ms</p>
              <p>{geo ? [
                geo.country_code, geo.timezone,
                geo.latitude != null && geo.longitude != null ? `${geo.latitude}, ${geo.longitude}` : null,
                geo.source,
              ].filter(Boolean).join(" · ") : "Geography unknown"}</p>
            </>
          ) : (
            <p className="text-red-700">{typeof result === "string" ? result : checkErrors[result?.error_code ?? ""] ?? "Check failed."}</p>
          )}
          <time className="text-xs tabular-nums" dateTime={check.time.toISOString()}>{check.time.toLocaleTimeString()}</time>
        </>
      )}
    </div>
  );
}
