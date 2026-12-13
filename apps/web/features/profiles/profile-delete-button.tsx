import { deleteProfile } from "./profile-actions";
import { DeleteRecordButton } from "../shared/ui/delete-record-button";

/** Confirms removing a profile from the registry. */
export function ProfileDeleteButton({ id, name, returnPage, query, disabled, inMenu }: {
  id: string; name: string; returnPage?: number; query?: string; disabled?: boolean; inMenu?: boolean;
}) {
  return (
    <DeleteRecordButton recordType="profile" name={name} onDelete={deleteProfile.bind(null, id, returnPage, query)}
      description="Browser files, including cookies, will be permanently deleted. Session history will be kept." disabled={disabled} inMenu={inMenu} />
  );
}
