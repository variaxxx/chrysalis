import { notFound } from "next/navigation";
import { readApi } from "../shared/api/api";
import type { Proxy } from "./proxy-models";

/** Loads one saved proxy and treats an invalid identifier as a missing record. */
export function readProxy(id: string) {
  if (!/^[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}$/i.test(id)) notFound();
  return readApi<Proxy>(`/proxies/${encodeURIComponent(id)}`);
}
