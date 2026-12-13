"use client";

import { ArrowUpFromLine, FileZipper, Xmark } from "@gravity-ui/icons";
import { Button } from "@heroui/react";
import { useRouter } from "next/navigation";
import { useId, useRef, useState, type DragEvent, type FormEvent } from "react";
import { primary, secondary } from "../shared/ui/button-styles";
import { WorkspaceModal } from "../shared/ui/workspace-modal";

type UploadState = "idle" | "uploading" | "processing";
type ImportResult = { status: number; body: { id?: string; detail?: unknown } | null };
const maxArchiveSize = 2 * 1024 ** 3;
const closeButton = "grid size-9 shrink-0 place-items-center rounded-lg text-slate-600 hover:bg-slate-100 hover:text-slate-900 disabled:opacity-50";

/** Shows the selected file size in the most readable unit. */
function formatSize(bytes: number) {
  const unit = bytes >= 1024 ** 3 ? 3 : bytes >= 1024 ** 2 ? 2 : bytes >= 1024 ? 1 : 0;
  return `${new Intl.NumberFormat("en", { maximumFractionDigits: 1 }).format(bytes / 1024 ** unit)} ${["B", "KiB", "MiB", "GiB"][unit]}`;
}

/** Uploads the ZIP as raw bytes and reports transfer progress. */
function sendArchive(file: File, name: string, onProgress: (progress: number) => void, onUploaded: () => void) {
  return new Promise<ImportResult>((resolve, reject) => {
    const request = new XMLHttpRequest();
    const query = new URLSearchParams();
    if (name) query.set("name", name);
    request.open("POST", `/profiles/import?${query}`);
    request.responseType = "json";
    request.setRequestHeader("Content-Type", "application/zip");
    request.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress(Math.round(event.loaded / event.total * 100));
    };
    request.upload.onload = onUploaded;
    request.onload = () => resolve({ status: request.status, body: request.response });
    request.onerror = () => reject(new Error("Archive upload failed"));
    request.send(file);
  });
}

/** Opens the profile import dialog with keyboard and drag-and-drop file selection. */
export function ImportZip() {
  const [open, setOpen] = useState(false);
  const form = useRef<HTMLFormElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const dropTarget = useRef<HTMLButtonElement>(null);
  const dragDepth = useRef(0);
  const router = useRouter();
  const limitsId = useId();
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [phase, setPhase] = useState<UploadState>("idle");
  const [progress, setProgress] = useState<number>();
  const [error, setError] = useState<string | null>(null);
  const pending = phase !== "idle";

  /** Validates picker and drop selections through the same path. */
  function selectFiles(files: FileList) {
    const candidate = files[0];
    const message = files.length !== 1 ? "Choose one ZIP archive."
      : !/\.zip$/i.test(candidate.name) ? "Choose a file with the .zip extension."
      : !candidate.size ? "The ZIP archive is empty."
      : candidate.size > maxArchiveSize ? "The ZIP archive exceeds 2 GiB." : null;
    setError(message);
    setFile(message ? null : candidate);
  }

  /** Stops the browser from opening a file dropped outside the upload area. */
  function preventFileNavigation(event: DragEvent) {
    if (event.dataTransfer.types.includes("Files")) event.preventDefault();
  }

  /** Clears ephemeral import state when the dialog is dismissed. */
  function close() {
    setOpen(false);
    form.current?.reset();
    dragDepth.current = 0;
    setDragging(false);
    setFile(null);
    setError(null);
    setProgress(undefined);
  }

  /** Imports the selected archive and opens the new profile. */
  async function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || pending) return;

    const name = String(new FormData(event.currentTarget).get("name") ?? "").trim();
    setProgress(undefined);
    setPhase("uploading");
    setError(null);

    try {
      const { status, body } = await sendArchive(file, name, setProgress, () => setPhase("processing"));
      if (status === 401) {
        close();
        router.replace("/login");
        return;
      }
      if (status !== 201 || typeof body?.id !== "string") {
        setError(typeof body?.detail === "string" ? body.detail : "Could not import the archive.");
        return;
      }
      close();
      router.push(`/profiles/${encodeURIComponent(body.id)}`);
    } catch {
      setError("Could not upload the archive. Try again.");
    } finally {
      setPhase("idle");
    }
  }

  return (
    <WorkspaceModal title="Import profile" open={open} onClose={close} busy={pending} onFileDrag={preventFileNavigation}
      trigger={(
        <Button variant="secondary" className="min-h-10 rounded-lg!" onPress={() => setOpen(true)}>
          <ArrowUpFromLine className="size-4" aria-hidden="true" /> Import ZIP
        </Button>
      )}>
      <form ref={form} onSubmit={upload} aria-busy={pending} className="grid gap-5 px-5 pt-5 sm:px-6">
        <div className="grid gap-1">
          <p className="text-sm font-medium">ZIP archive</p>
          <input ref={input} type="file" accept=".zip,application/zip" hidden disabled={pending}
            onChange={(event) => {
              const files = event.currentTarget.files;
              if (files?.length) selectFiles(files);
              event.currentTarget.value = "";
            }} />
          <button type="button" ref={dropTarget} disabled={pending} aria-describedby={limitsId}
            className={`grid min-h-32 w-full justify-items-center gap-2 rounded-xl px-4 py-5 text-center transition-colors focus-visible:outline-2 focus-visible:outline-blue-600 disabled:opacity-60 ${dragging ? "bg-blue-100 text-blue-800" : "bg-slate-100 text-slate-700 hover:bg-blue-50 hover:text-blue-800"}`}
            onClick={() => input.current?.click()}
            onDragEnter={(event) => {
              if (!event.dataTransfer.types.includes("Files") || pending) return;
              event.preventDefault();
              dragDepth.current += 1;
              setDragging(true);
            }}
            onDragOver={(event) => {
              if (!event.dataTransfer.types.includes("Files")) return;
              event.preventDefault();
              event.dataTransfer.dropEffect = pending ? "none" : "copy";
            }}
            onDragLeave={() => {
              dragDepth.current = Math.max(0, dragDepth.current - 1);
              if (!dragDepth.current) setDragging(false);
            }}
            onDrop={(event) => {
              event.preventDefault();
              dragDepth.current = 0;
              setDragging(false);
              if (!pending && event.dataTransfer.files.length) selectFiles(event.dataTransfer.files);
            }}>
            <ArrowUpFromLine className="size-6" aria-hidden="true" />
            <span className="text-sm font-semibold">
              {dragging ? "Drop the ZIP archive here" : file ? "Drop or choose a replacement" : "Drop a ZIP archive here or choose a file"}
            </span>
            <span id={limitsId} className="text-xs text-slate-600">One ZIP file, up to 2 GiB</span>
          </button>
        </div>

        {file && (
          <div className="flex items-center gap-3 rounded-xl bg-slate-50 p-3" aria-live="polite">
            <FileZipper className="size-5 shrink-0 text-slate-600" aria-hidden="true" />
            <div className="min-w-0 flex-1">
              <p className="break-all text-sm font-medium">{file.name}</p>
              <p className="text-xs text-slate-600">{formatSize(file.size)}</p>
            </div>
            <button type="button" aria-label="Remove archive" disabled={pending} className={closeButton}
              onClick={() => { setFile(null); setError(null); dropTarget.current?.focus(); }}>
              <Xmark className="size-4" aria-hidden="true" />
            </button>
          </div>
        )}

        <label className="text-sm font-medium">
          New name <span className="font-normal text-slate-600">(optional)</span>
          <input className="mt-1 block h-11 w-full rounded-xl border border-slate-200/80 bg-slate-100 px-3 text-sm focus-visible:outline-2 focus-visible:outline-blue-600"
            name="name" maxLength={64} disabled={pending} />
        </label>
        {pending && (
          <div className="grid gap-2">
            <p role="status" className="text-sm text-slate-600">{phase === "processing" ? "Importing profile…" : "Uploading archive…"}</p>
            {phase === "uploading" && <progress aria-label="Archive upload" max={100} value={progress} className="h-2 w-full accent-blue-600" />}
          </div>
        )}
        {error && <p role="alert" className="text-sm text-red-700">{error}</p>}

        <div className="-mx-5 flex justify-end gap-2 bg-slate-50 px-5 py-4 sm:-mx-6 sm:px-6">
          <button type="button" className={secondary} onClick={close} disabled={pending}>Cancel</button>
          <button type="submit" className={primary} disabled={!file || pending}>Import profile</button>
        </div>
      </form>
    </WorkspaceModal>
  );
}
