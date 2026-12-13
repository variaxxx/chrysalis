"use client";

import { Xmark } from "@gravity-ui/icons";
import { Button, Modal } from "@heroui/react";
import type { DragEventHandler, ReactNode } from "react";

/** Provides consistent HeroUI modal chrome for workspace forms. */
export function WorkspaceModal({ title, open, onClose, trigger, busy, onFileDrag, children }: {
  title: string;
  open: boolean;
  onClose: () => void;
  trigger?: ReactNode;
  busy?: boolean;
  onFileDrag?: DragEventHandler<HTMLDivElement>;
  children: ReactNode;
}) {
  return (
    <Modal isOpen={open} onOpenChange={(next) => { if (!next && !busy) onClose(); }}>
      {trigger}
      <Modal.Backdrop isDismissable={false} isKeyboardDismissDisabled={busy}>
        <Modal.Container placement="center" className="sm:w-full">
          <Modal.Dialog className="max-w-xl rounded-2xl bg-white p-0 text-slate-900 shadow-xl">
            <div className="max-h-[calc(100dvh_-_2rem)] overflow-y-auto rounded-2xl"
              onDragOver={onFileDrag} onDrop={onFileDrag}>
              <Modal.Header className="flex-row items-start justify-between gap-4 px-5 pt-5 pb-1 sm:px-6">
                <Modal.Heading className="text-xl font-semibold">{title}</Modal.Heading>
                <Button isIconOnly variant="ghost" aria-label="Close dialog" isDisabled={busy}
                  className="-mr-1 size-8 min-w-8 rounded-lg!" onPress={onClose}>
                  <Xmark className="size-5" aria-hidden="true" />
                </Button>
              </Modal.Header>
              {children}
            </div>
          </Modal.Dialog>
        </Modal.Container>
      </Modal.Backdrop>
    </Modal>
  );
}
