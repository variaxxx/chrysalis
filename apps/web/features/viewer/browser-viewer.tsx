"use client";

import { ArrowLeft, ArrowRotateRight, ArrowsExpand, Display, Play, Square, Xmark } from "@gravity-ui/icons";
import { AlertDialog, Button } from "@heroui/react";
import Link from "next/link";
import { useEffect, useRef, useState, useTransition } from "react";
import { ViewerUpload } from "./viewer-upload";
import { browserAction } from "./actions";
import { BrowserStatus } from "./browser-status-badge";
import { secondary } from "../shared/ui/button-styles";
import { useBrowserViewer } from "./use-browser-viewer";

const phaseLabels = {
  checking: "Checking browser…",
  idle: "The browser is stopped.",
  starting: "Waiting for the browser to start…",
  connecting: "Connecting to the browser…",
  connected: "Connected",
  stopping: "Stopping the browser…",
  ended: "The browser session ended.",
  unavailable: "Browser view unavailable",
  disconnected: "Disconnected",
};

/** Displays a dedicated remote-browser workspace with lifecycle controls. */
export function BrowserViewer({ id, name, initialStatus, returnHref }: {
  id: string; name: string; initialStatus: string; returnHref: string;
}) {
  const { screen, state, retry } = useBrowserViewer(id, initialStatus);
  const stage = useRef<HTMLDivElement>(null);
  const enterButton = useRef<HTMLButtonElement>(null);
  const exitButton = useRef<HTMLButtonElement>(null);
  const wasExpanded = useRef(false);
  const [nativeFullscreen, setNativeFullscreen] = useState(false);
  const [immersive, setImmersive] = useState(false);
  const expanded = nativeFullscreen || immersive;
  const [stopOpen, setStopOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pending, start] = useTransition();
  const running = state.status === "running" || state.status === "starting";
  const busy = state.phase === "checking" || state.phase === "connecting" || pending;

  useEffect(() => {
    /** Tracks entry and exit through the browser's own fullscreen controls. */
    function syncFullscreen() {
      setNativeFullscreen(document.fullscreenElement === stage.current);
    }
    document.addEventListener("fullscreenchange", syncFullscreen);
    return () => document.removeEventListener("fullscreenchange", syncFullscreen);
  }, []);

  useEffect(() => {
    if (!immersive) return;

    /** Lets Escape close the in-page expanded view. */
    function closeImmersive(event: KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        setImmersive(false);
      }
    }
    window.addEventListener("keydown", closeImmersive, true);
    return () => window.removeEventListener("keydown", closeImmersive, true);
  }, [immersive]);

  useEffect(() => {
    if (expanded) exitButton.current?.focus({ preventScroll: true });
    else if (wasExpanded.current) enterButton.current?.focus({ preventScroll: true });
    wasExpanded.current = expanded;
  }, [expanded]);

  /** Starts or stops the profile and fetches its updated live status. */
  function run(operation: "start" | "stop") {
    setError(null);
    start(async () => {
      const failure = await browserAction(id, operation);
      if (failure) {
        setError(failure);
        return;
      }
      setStopOpen(false);
      retry();
    });
  }

  /** Expands only the remote screen, using the viewport when native fullscreen fails. */
  async function toggleFullscreen() {
    const element = stage.current;
    if (!element) return;

    if (document.fullscreenElement === element) {
      await document.exitFullscreen().catch(() => setError("Could not exit fullscreen."));
      return;
    }
    if (immersive) {
      setImmersive(false);
      return;
    }
    if (document.fullscreenEnabled && element.requestFullscreen) {
      try {
        await element.requestFullscreen();
        return;
      } catch {
        // Embedded browsers can reject fullscreen even when the API is present.
      }
    }
    setImmersive(true);
  }

  return (
    <main className="mx-[calc((100%_-_100dvw)/2)] flex h-dvh w-dvw flex-col bg-slate-950 text-white">
      <header inert={expanded} className="flex flex-wrap items-center justify-between gap-3 bg-white px-4 py-3 text-slate-900 sm:px-6">
        <div className="flex min-w-0 items-center gap-3">
          <Link href={returnHref} className={secondary}><ArrowLeft className="size-4" aria-hidden="true" /> Back to profile</Link>
          <div className="min-w-0">
            <h1 className="truncate text-base font-semibold">{name}</h1>
            <p role="status" className="text-xs text-slate-600">{phaseLabels[state.phase]}</p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {state.phase === "connected" && state.sessionId && (
            <ViewerUpload key={state.sessionId} id={id} session={state.sessionId} stage={stage} expanded={expanded} />
          )}
          <BrowserStatus status={state.status} />
          <Button variant="secondary" className="rounded-lg!" isDisabled={busy} onPress={() => { setError(null); retry(); }}>
            <ArrowRotateRight className="size-4" aria-hidden="true" /> Reconnect
          </Button>
          <Button ref={enterButton} variant="secondary" className="rounded-lg!" onPress={toggleFullscreen}>
            <ArrowsExpand className="size-4" aria-hidden="true" /> Fullscreen
          </Button>
          {running ? (
            <AlertDialog isOpen={stopOpen} onOpenChange={(next) => {
              if (pending) return;
              if (next) setError(null);
              setStopOpen(next);
            }}>
              <Button variant="danger-soft" className="rounded-lg!" isDisabled={pending}>
                <Square className="size-4" aria-hidden="true" /> Stop browser
              </Button>
              <AlertDialog.Backdrop isKeyboardDismissDisabled={pending}>
                <AlertDialog.Container placement="center">
                  <AlertDialog.Dialog>
                    <AlertDialog.Header><AlertDialog.Heading>Stop browser?</AlertDialog.Heading></AlertDialog.Header>
                    <AlertDialog.Body>
                      <p>This will close the remote browser window.</p>
                      {error && <p role="alert" className="mt-2 text-sm text-red-700">{error}</p>}
                    </AlertDialog.Body>
                    <AlertDialog.Footer>
                      <Button variant="secondary" autoFocus className="rounded-lg!" isDisabled={pending} onPress={() => setStopOpen(false)}>Cancel</Button>
                      <Button variant="danger-soft" className="rounded-lg!" isPending={pending} onPress={() => run("stop")}>Stop browser</Button>
                    </AlertDialog.Footer>
                  </AlertDialog.Dialog>
                </AlertDialog.Container>
              </AlertDialog.Backdrop>
            </AlertDialog>
          ) : state.status !== "stopping" && (
            <Button variant="primary" className="rounded-lg!" isDisabled={busy} onPress={() => run("start")}>
              <Play className="size-4" aria-hidden="true" /> Start browser
            </Button>
          )}
        </div>
      </header>

      {error && !stopOpen && <p role="alert" className="bg-red-50 px-4 py-2 text-sm text-red-800 sm:px-6">{error}</p>}
      <div ref={stage}
        className={`min-h-0 overflow-hidden bg-slate-950 text-white fullscreen:h-full fullscreen:w-full ${immersive ? "fixed inset-0 z-50" : "relative flex-1"}`}>
        <div ref={screen} aria-label="Remote browser screen" className="absolute inset-0 overflow-hidden" />
        {state.phase !== "connected" && (
          <div className="pointer-events-none absolute inset-0 grid place-items-center px-6 text-center">
            <div className="max-w-sm">
              <Display className="mx-auto mb-4 size-8 text-slate-400" aria-hidden="true" />
              <p className="font-medium">{phaseLabels[state.phase]}</p>
              {state.message && <p className="mt-2 text-sm text-slate-300">{state.message}</p>}
            </div>
          </div>
        )}
        {expanded && (
          <Button ref={exitButton} variant="secondary" className="absolute right-4 bottom-4 rounded-lg! shadow-lg"
            onPress={toggleFullscreen}>
            <Xmark className="size-4" aria-hidden="true" /> Exit fullscreen
          </Button>
        )}
      </div>
    </main>
  );
}
