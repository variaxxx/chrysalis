import type { ReactNode } from "react";
import { Workspace } from "../../features/workspace/workspace";

/** Shares the signed-in workspace across its top-level sections. */
export default function WorkspaceLayout({ children }: { children: ReactNode }) {
  return <Workspace>{children}</Workspace>;
}
