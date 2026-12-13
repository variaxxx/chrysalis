import { deleteProxy } from "./proxy-actions";
import { DeleteRecordButton } from "../shared/ui/delete-record-button";

/** Confirms removing a saved proxy. */
export function ProxyDeleteButton({ id, name, inMenu, query }: { id: string; name: string; inMenu?: boolean; query?: string }) {
  return <DeleteRecordButton recordType="proxy" name={name} onDelete={deleteProxy.bind(null, id, query)} inMenu={inMenu} />;
}
