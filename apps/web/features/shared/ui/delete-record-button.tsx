"use client";

import { TrashBin } from "@gravity-ui/icons";
import { AlertDialog, Button } from "@heroui/react";
import Link from "next/link";
import { useState, useTransition } from "react";

type DeleteError = { message: string; link?: { href: string; label: string } };

/** Confirms deletion in a HeroUI alert dialog and preserves errors for retry. */
export function DeleteRecordButton({
  recordType,
  onDelete,
  description,
  name,
  disabled,
  inMenu,
}: {
  recordType: string;
  onDelete: () => Promise<DeleteError | null>;
  description?: string;
  name: string;
  disabled?: boolean;
  inMenu?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [pending, start] = useTransition();
  const [error, setError] = useState<DeleteError | null>(null);

  /** Keeps the confirmation open if the server rejects the deletion. */
  function confirm() {
    setError(null);
    start(async () => {
      const failure = await onDelete();
      if (failure) setError(failure);
      else setOpen(false);
    });
  }

  return (
    <AlertDialog
      isOpen={open}
      onOpenChange={(next) => {
        if (pending) return;
        if (next) setError(null);
        setOpen(next);
      }}
    >
      <Button
        variant="danger-soft"
        className={
          inMenu ? "w-full justify-start rounded-md!" : "min-h-10 rounded-lg!"
        }
        isDisabled={disabled || pending}
      >
        <TrashBin className="size-4" aria-hidden="true" />
        Delete
      </Button>
      <AlertDialog.Backdrop isKeyboardDismissDisabled={pending}>
        <AlertDialog.Container placement="center">
          <AlertDialog.Dialog>
            <AlertDialog.Header>
              <TrashBin className="size-6 text-red-700" aria-hidden="true" />
              <AlertDialog.Heading>Delete {recordType}?</AlertDialog.Heading>
            </AlertDialog.Header>
            <AlertDialog.Body>
              <p>
                <strong className="break-words font-semibold">{name}</strong>{" "}
                will be removed.
              </p>
              {description && <p className="mt-2">{description}</p>}
              {error && (
                <p role="alert" className="mt-3 text-sm text-red-700">
                  {error.message}
                  {error.link && (
                    <> <Link href={error.link.href} className="font-medium underline">{error.link.label}</Link></>
                  )}
                </p>
              )}
            </AlertDialog.Body>
            <AlertDialog.Footer>
              <Button
                type="button"
                variant="secondary"
                className="min-h-10 rounded-lg!"
                autoFocus
                isDisabled={pending}
                onPress={() => setOpen(false)}
              >
                Cancel
              </Button>
              <Button
                type="button"
                variant="danger-soft"
                className="min-h-10 rounded-lg!"
                isPending={pending}
                isDisabled={disabled}
                onPress={confirm}
              >
                {pending ? "Deleting…" : `Delete ${recordType}`}
              </Button>
            </AlertDialog.Footer>
          </AlertDialog.Dialog>
        </AlertDialog.Container>
      </AlertDialog.Backdrop>
    </AlertDialog>
  );
}
