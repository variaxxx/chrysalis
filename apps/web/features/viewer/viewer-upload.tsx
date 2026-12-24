import { ArrowUpFromLine, Xmark } from "@gravity-ui/icons";
import { Button } from "@heroui/react";
import { useCallback, useEffect, useRef, useState, type RefObject } from "react";
import { createPortal } from "react-dom";

/** Transfers local files into the current remote file picker. */
export function ViewerUpload({ id, session, stage, expanded }: {
  id: string; session: string; stage: RefObject<HTMLDivElement | null>; expanded: boolean;
}) {
  const input = useRef<HTMLInputElement>(null);
  const active = useRef<XMLHttpRequest | null>(null);
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(false);

  /** Sends files sequentially so the session quota includes earlier files. */
  const upload = useCallback((files: File[]) => {
    if (active.current || !files.length) return;
    setBusy(true);
    setFailed(false);

    /** Advances only after the API confirms that the file is available. */
    function send(index: number) {
      const file = files[index];
      const xhr = new XMLHttpRequest();
      active.current = xhr;
      const query = new URLSearchParams({ name: file.name, session_id: session });
      xhr.open("POST", `/profiles/${encodeURIComponent(id)}/browser/uploads?${query}`);
      xhr.setRequestHeader("Content-Type", "application/octet-stream");
      xhr.responseType = "json";
      const label = `${index + 1}/${files.length} · ${file.name}`;
      setMessage(label);
      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable && event.total) setMessage(`${label} · ${Math.round(100 * event.loaded / event.total)}%`);
      };
      xhr.onloadend = () => {
        if (active.current !== xhr) return;
        active.current = null;
        if (xhr.status === 200 && xhr.response?.directory) {
          if (index + 1 < files.length) return send(index + 1);
          setMessage(`Uploaded ${files.length}. In the remote file picker, press Ctrl+L and open ${xhr.response.directory}/`);
        } else {
          setFailed(true);
          const detail = xhr.response?.detail;
          setMessage(`${label} · ${typeof detail === "string" ? detail : "Upload failed. Try again."}`);
        }
        setBusy(false);
      };
      xhr.send(file);
    }
    send(0);
  }, [id, session]);

  useEffect(() => {
    const host = stage.current;
    if (!host) return;
    /** Suppresses local navigation when dropping onto the VNC canvas. */
    function over(event: DragEvent) {
      if (!event.dataTransfer?.types.includes("Files")) return;
      event.preventDefault();
      event.dataTransfer.dropEffect = active.current ? "none" : "copy";
      setDragging(!active.current);
    }
    /** Hides the target when leaving the viewer. */
    function leave(event: DragEvent) {
      if (!host?.contains(event.relatedTarget as Node | null)) setDragging(false);
    }
    /** Accepts a batch from the local desktop. */
    function drop(event: DragEvent) {
      event.preventDefault();
      setDragging(false);
      upload(Array.from(event.dataTransfer?.files ?? []));
    }
    host.addEventListener("dragover", over);
    host.addEventListener("dragleave", leave);
    host.addEventListener("drop", drop);
    return () => {
      host.removeEventListener("dragover", over);
      host.removeEventListener("dragleave", leave);
      host.removeEventListener("drop", drop);
      const xhr = active.current;
      active.current = null;
      xhr?.abort();
    };
  }, [stage, upload]);

  /** Stops the queue without removing completed files. */
  function dismiss() {
    const xhr = active.current;
    active.current = null;
    xhr?.abort();
    setBusy(false);
    setMessage("");
  }

  const control = <span title="Drop files on the screen or choose files. Up to 100 MiB and 100 files per session."><Button variant="secondary" className="rounded-lg!" isDisabled={busy}
    onPress={() => input.current?.click()}>
    <ArrowUpFromLine className="size-4" aria-hidden="true" /> Upload files
  </Button></span>;

  return <>
    {!expanded && control}
    {stage.current && createPortal(<>
      <input hidden multiple type="file" ref={input} onChange={(event) => {
        upload(Array.from(event.target.files ?? []));
        event.target.value = "";
      }} />
      {expanded && <div className="absolute bottom-4 left-4 text-slate-900">{control}</div>}
      {dragging && <div className="pointer-events-none absolute inset-2 grid place-items-center rounded-xl border-2 border-dashed border-white bg-slate-950/70">
        Drop files to upload · 100 MiB per session
      </div>}
      {message && <div className="absolute inset-x-3 top-3 mx-auto flex w-fit max-w-[90%] items-center gap-3 rounded-lg bg-white px-4 py-2 text-sm text-slate-900 shadow-lg">
        <span role={failed ? "alert" : "status"} className={failed ? "break-all text-red-700" : "break-all"}>{message}</span>
        <button type="button" className="cursor-pointer p-1" aria-label={busy ? "Cancel upload" : "Dismiss"} onClick={dismiss}>
          {busy ? "Cancel" : <Xmark className="size-4" />}
        </button>
      </div>}
    </>, stage.current)}
  </>;
}
