import { deleteProfile } from "./profile-actions";
import { DeleteRecordButton } from "../shared/ui/delete-record-button";

/** Confirms removing a profile from the registry. */
export function ProfileDeleteButton({ id, name, returnPage, disabled, inMenu }: {
  id: string; name: string; returnPage?: number; disabled?: boolean; inMenu?: boolean;
}) {
  return (
    <DeleteRecordButton recordType="profile" name={name} onDelete={deleteProfile.bind(null, id, returnPage)}
      description="Browser files and session history will be kept." disabled={disabled} inMenu={inMenu} />
  );
}
