"use client";

import { ArrowRotateLeft } from "@gravity-ui/icons";
import { AlertDialog, Button } from "@heroui/react";
import { useState, useTransition } from "react";
import { resetProfileFingerprint } from "./profile-actions";

/** Confirms fingerprint reset and reports when regeneration will take place. */
export function ResetFingerprintButton({ id, disabled }: { id: string; disabled: boolean }) {
  const [open, setOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reset, setReset] = useState(false);
  const [pending, start] = useTransition();

  return (
    <div>
      <AlertDialog isOpen={open} onOpenChange={(next) => {
        if (pending) return;
        if (next) setError(null);
        setOpen(next);
      }}>
        <Button variant="danger-soft" className="min-h-10 rounded-lg!" isDisabled={disabled}>
          <ArrowRotateLeft className="size-4" aria-hidden="true" /> Reset fingerprint
        </Button>
        <AlertDialog.Backdrop isKeyboardDismissDisabled={pending}>
          <AlertDialog.Container placement="center">
            <AlertDialog.Dialog>
              <AlertDialog.Header><AlertDialog.Heading>Reset fingerprint?</AlertDialog.Heading></AlertDialog.Header>
              <AlertDialog.Body>
                <p>The saved fingerprint will be cleared. A new one will be generated at the next browser launch.</p>
                {error && <p role="alert" className="mt-2 text-sm text-red-700">{error}</p>}
              </AlertDialog.Body>
              <AlertDialog.Footer>
                <Button variant="secondary" className="rounded-lg!" autoFocus isDisabled={pending} onPress={() => setOpen(false)}>Cancel</Button>
                <Button variant="danger-soft" className="rounded-lg!" isPending={pending} isDisabled={disabled} onPress={() => {
                  setError(null);
                  start(async () => {
                    const failure = await resetProfileFingerprint(id);
                    if (failure) setError(failure);
                    else {
                      setReset(true);
                      setOpen(false);
                    }
                  });
                }}> {pending ? "Resetting…" : "Reset fingerprint"} </Button>
              </AlertDialog.Footer>
            </AlertDialog.Dialog>
          </AlertDialog.Container>
        </AlertDialog.Backdrop>
      </AlertDialog>
      {reset && <p role="status" className="mt-2 text-sm text-emerald-800">A new fingerprint will be generated at the next launch.</p>}
    </div>
  );
}
