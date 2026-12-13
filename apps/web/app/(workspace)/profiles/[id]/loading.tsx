import { LoadingState, SettingsSkeleton } from "../../../../features/shared/ui/page-skeletons";

/** Shows a section placeholder beneath the persistent profile navigation. */
export default function ProfileLoading() {
  return <LoadingState label="Loading profile section"><SettingsSkeleton /></LoadingState>;
}
