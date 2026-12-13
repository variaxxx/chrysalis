"use client";

import { Button } from "@heroui/react";
import { useState } from "react";
import { BrowserStatus } from "../viewer/browser-status-badge";
import { WorkspaceModal } from "../shared/ui/workspace-modal";

/** Shows complete session diagnostics without expanding the history table. */
export function SessionDetailsDialog({ profileName, status, fields }: {
  profileName: string; status: string; fields: ReadonlyArray<readonly [string, string | number]>;
}) {
  const [open, setOpen] = useState(false);

  return (
    <WorkspaceModal title="Session details" open={open} onClose={() => setOpen(false)}
      trigger={<Button variant="secondary" className="rounded-lg!" aria-label={`Details for ${profileName} session`}
        onPress={() => setOpen(true)}>Details</Button>}>
      <div className="space-y-5 px-5 py-5 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="min-w-0 break-words font-medium">{profileName}</p>
          <BrowserStatus status={status} />
        </div>
        <dl className="grid gap-x-6 gap-y-4 text-sm sm:grid-cols-2">
          {fields.map(([label, value]) => (
            <div key={label} className={label === "Session ID" ? "min-w-0 sm:col-span-2" : "min-w-0"}>
              <dt className="text-slate-600">{label}</dt>
              <dd className="mt-1 break-all font-medium">{value}</dd>
            </div>
          ))}
        </dl>
        <div className="flex justify-end">
          <Button variant="secondary" className="min-h-10 rounded-lg!" onPress={() => setOpen(false)}>Close</Button>
        </div>
      </div>
    </WorkspaceModal>
  );
}
