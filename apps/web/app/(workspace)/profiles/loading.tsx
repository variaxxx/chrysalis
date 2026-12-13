import { RegistrySkeleton } from "../../../features/shared/ui/page-skeletons";

/** Shows the profile registry placeholders during navigation. */
export default function ProfilesLoading() {
  return <RegistrySkeleton profiles />;
}
