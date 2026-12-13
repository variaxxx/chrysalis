import { deleteProxy } from "./proxy-actions";
import { DeleteRecordButton } from "../shared/ui/delete-record-button";

/** Confirms removing a saved proxy. */
export function ProxyDeleteButton({ id, name, inMenu }: { id: string; name: string; inMenu?: boolean }) {
  return <DeleteRecordButton recordType="proxy" name={name} onDelete={deleteProxy.bind(null, id)} inMenu={inMenu} />;
}
