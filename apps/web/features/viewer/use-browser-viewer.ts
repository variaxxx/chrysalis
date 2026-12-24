"use client";

import { isApiUnavailable, unavailableMessage } from "../shared/api/failure";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import type RFB from "@novnc/novnc";
import { decodeConnection, type ViewerConnection } from "./connection";

type ViewerPhase = "checking" | "idle" | "starting" | "connecting" | "connected" | "stopping" | "ended" | "unavailable" | "disconnected";
type ViewerState = { phase: ViewerPhase; status: string; sessionId?: string; message?: string };

const requestInterval = 1800;

/** Connects noVNC to a fresh ticket and tracks the current browser session. */
export function useBrowserViewer(id: string, initialStatus: string) {
  const router = useRouter();
  const screen = useRef<HTMLDivElement>(null);
  const hadSession = useRef(["starting", "running", "stopping"].includes(initialStatus));
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<ViewerState>({ phase: "checking", status: initialStatus });

  useEffect(() => {
    const host = screen.current;
    if (!host) return;

    const controller = new AbortController();
    const target = document.createElement("div");
    target.className = "size-full";
    host.append(target);
    let timer: number | undefined;
    let handshakeTimer: number | undefined;
    let client: RFB | undefined;
    let status = initialStatus;
    let retriedHandshake = false;

    /** Shows a connection error without exposing the stream address. */
    function connectionFailed() {
      setState({ phase: "disconnected", status, message: "Could not connect. Try reconnecting to the browser." });
    }

    /** Fetches the latest browser state and opens its stream when ready. */
    async function connect() {
      try {
        const response = await fetch(`/profiles/${encodeURIComponent(id)}/browser/connection`, {
          cache: "no-store",
          signal: controller.signal,
        });
        if (controller.signal.aborted) return;
        if (response.status === 401 || (response.redirected && new URL(response.url).pathname === "/login")) {
          router.replace("/login");
          return;
        }
        if (response.status === 404) {
          setState({ phase: "unavailable", status: "stopped", message: "This profile could not be found. It may have been deleted." });
          return;
        }
        if (isApiUnavailable(response)) {
          setState({ phase: "disconnected", status, message: unavailableMessage });
          return;
        }
        if (!response.ok) throw new Error("Browser status is unavailable");

        const browser: ViewerConnection = await response.json();
        if (controller.signal.aborted) return;
        status = browser.status;

        if (status === "starting" || status === "stopping") {
          hadSession.current = true;
          setState({ phase: status, status });
          timer = window.setTimeout(connect, requestInterval);
          return;
        }
        if (status !== "running") {
          setState({ phase: hadSession.current ? "ended" : "idle", status });
          return;
        }
        hadSession.current = true;
        if (!browser.connectionUrl) {
          setState({
            phase: "unavailable",
            status,
            message: browser.hasStream
              ? "The stream is unavailable from the current API address."
              : "This browser is running without a viewable stream.",
          });
          return;
        }

        setState({ phase: "connecting", status });
        const { url, protocols } = decodeConnection(browser.connectionUrl);
        const { default: RemoteFramebuffer } = await import("@novnc/novnc");
        if (controller.signal.aborted) return;

        let connected = false;
        const connection = new RemoteFramebuffer(target, url, { wsProtocols: protocols });
        client = connection;
        connection.scaleViewport = true;
        handshakeTimer = window.setTimeout(() => connection.disconnect(), 12000);

        connection.addEventListener("connect", () => {
          if (controller.signal.aborted) return;
          window.clearTimeout(handshakeTimer);
          connected = true;
          retriedHandshake = false;
          setState({ phase: "connected", status, sessionId: browser.sessionId });
        });
        connection.addEventListener("disconnect", () => {
          window.clearTimeout(handshakeTimer);
          if (controller.signal.aborted) return;
          client = undefined;
          if (!connected && retriedHandshake) {
            connectionFailed();
            return;
          }
          retriedHandshake = !connected;
          setState({ phase: "checking", status });
          timer = window.setTimeout(connect, 800);
        });
      } catch {
        if (!controller.signal.aborted) connectionFailed();
      }
    }

    void connect();
    return () => {
      controller.abort();
      window.clearTimeout(timer);
      window.clearTimeout(handshakeTimer);
      client?.disconnect();
      target.remove();
    };
  }, [attempt, id, initialStatus, router]);

  /** Restarts the connection check after a command or explicit retry. */
  function retry() {
    setState((current) => ({ phase: "checking", status: current.status }));
    setAttempt((current) => current + 1);
  }

  return { screen, state, retry };
}
