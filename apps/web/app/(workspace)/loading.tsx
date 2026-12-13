import { LoadingState, Placeholder, SettingsSkeleton } from "../../features/shared/ui/page-skeletons";

/** Keeps a workspace-shaped fallback while a route is resolved. */
export default function Loading() {
  return (
    <LoadingState label="Loading workspace">
      <div className="space-y-6">
        <Placeholder className="h-9 w-40" />
        <SettingsSkeleton />
      </div>
    </LoadingState>
  );
}
