"use client";

import { ArrowDownToLine, ArrowUpFromLine, FileZipper } from "@gravity-ui/icons";
import { Button } from "@heroui/react";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { primary, secondary } from "../shared/ui/button-styles";
import { WorkspaceModal } from "../shared/ui/workspace-modal";

const inputClass = "mt-1 block min-h-11 w-full rounded-xl border border-slate-200/80 bg-slate-100 px-3 py-2 text-sm focus-visible:outline-2 focus-visible:outline-blue-600";
const cookieLimit = 16 * 1024 ** 2;

/** Presents ZIP and cookie transfers while keeping browser data out of the page. */
export function ProfileData({ id, page, disabled, transferError }: {
  id: string; page: number; disabled: boolean; transferError?: string;
}) {
  const router = useRouter();
  const [dialog, setDialog] = useState<"download" | "import" | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [imported, setImported] = useState<number | null>(null);
  const base = `/profiles/${encodeURIComponent(id)}/transfer`;

  /** Closes the transfer dialog and clears file and error state. */
  function close() {
    setDialog(null);
    setFile(null);
    setError(null);
  }

  /** Sends a selected cookie file and reports only the number of imported entries. */
  async function importCookies(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || pending || disabled) return;

    setError(null);
    setImported(null);
    setPending(true);
    try {
      const response = await fetch(`${base}/cookies`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: file,
      });
      if (response.status === 401) {
        close();
        router.replace("/login");
        return;
      }
      const result = await response.json();
      if (!response.ok || typeof result.imported !== "number") {
        setError(typeof result.detail === "string" ? result.detail : "Could not import cookies.");
        if (response.status === 409) router.refresh();
        return;
      }
      setImported(result.imported);
      close();
    } catch {
      setError("Could not import cookies. Try again.");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="space-y-4">
      {disabled && <p role="status" className="rounded-xl bg-amber-50 px-4 py-3 text-sm text-amber-900">Stop the browser before transferring profile data.</p>}
      {transferError && (
        <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-800">
          {transferError === "busy" ? "Profile data is still in use. Stop the browser and try again." : transferError === "storage-full" ? "Not enough disk space for the profile archive." : "Could not download the file. Try again."}
        </p>
      )}
      <div className="grid items-start gap-5 lg:grid-cols-2">
        <section className="space-y-4 rounded-2xl bg-white p-5 sm:p-6">
          <h2 className="flex items-center gap-2 text-base font-semibold"><FileZipper className="size-5 text-slate-600" aria-hidden="true" /> Profile archive</h2>
          <p className="text-sm text-slate-600">Download a ZIP snapshot of browser data and website sessions. Proxy assignments and tags are excluded.</p>
          <form action={`${base}/zip`} method="get">
            <input type="hidden" name="page" value={page} />
            <button type="submit" className={primary} disabled={disabled}>
              <ArrowDownToLine className="size-4" aria-hidden="true" /> Download ZIP
            </button>
          </form>
        </section>

        <section className="space-y-4 rounded-2xl bg-white p-5 sm:p-6">
          <h2 className="text-base font-semibold">Cookies</h2>
          <p className="text-sm text-slate-600">Export persistent cookies as JSON, or import a cookie bundle into this profile.</p>
          <div className="flex flex-wrap gap-2">
            <WorkspaceModal title="Download cookies" open={dialog === "download"} onClose={close}
              trigger={<Button variant="secondary" className="min-h-10 rounded-lg!" isDisabled={disabled} onPress={() => setDialog("download")}>
                <ArrowDownToLine className="size-4" aria-hidden="true" /> Download JSON
              </Button>}>
              <form action={`${base}/cookies`} method="get" className="grid gap-5 p-5 sm:p-6">
                <input type="hidden" name="page" value={page} />
                <label className="text-sm font-medium">Domains (optional)
                  <textarea name="domain" rows={3} className={inputClass} placeholder="example.com" />
                </label>
                <p className="text-sm text-slate-600">Separate domains with commas or new lines. Leave blank to download all cookies.</p>
                <div className="flex justify-end gap-2">
                  <button type="button" className={secondary} onClick={close}>Cancel</button>
                  <button type="submit" className={primary} disabled={disabled}>Download JSON</button>
                </div>
              </form>
            </WorkspaceModal>
            <WorkspaceModal title="Import cookies" open={dialog === "import"} onClose={close} busy={pending}
              trigger={<Button variant="secondary" className="min-h-10 rounded-lg!" isDisabled={disabled} onPress={() => setDialog("import")}>
                <ArrowUpFromLine className="size-4" aria-hidden="true" /> Import JSON
              </Button>}>
              <form onSubmit={importCookies} aria-busy={pending} className="grid gap-5 p-5 sm:p-6">
                <p className="text-sm text-slate-600">Matching cookies will be replaced. Choose a JSON bundle with up to 10,000 cookies and a maximum size of 16 MiB.</p>
                <label className="text-sm font-medium">Cookie bundle
                  <input type="file" accept=".json,application/json" className={inputClass} disabled={pending}
                    onChange={(event) => {
                      const selected = event.currentTarget.files?.[0] ?? null;
                      const invalid = selected && (!/\.json$/i.test(selected.name) || !selected.size || selected.size > cookieLimit);
                      setFile(invalid ? null : selected);
                      setError(invalid ? "Choose a non-empty JSON file up to 16 MiB." : null);
                    }} />
                </label>
                {file && <p className="break-all text-sm text-slate-600">{file.name} · {(file.size / 1024).toLocaleString("en", { maximumFractionDigits: 1 })} KiB</p>}
                {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
                <div className="flex justify-end gap-2">
                  <button type="button" className={secondary} onClick={close} disabled={pending}>Cancel</button>
                  <button type="submit" className={primary} disabled={!file || pending || disabled}>{pending ? "Importing…" : "Import JSON"}</button>
                </div>
              </form>
            </WorkspaceModal>
          </div>
          {imported !== null && <p role="status" className="text-sm text-emerald-800">Cookies imported: {imported}.</p>}
        </section>
      </div>
    </div>
  );
}
