import type { ReactNode } from "react";
import { ProxyChecksProvider } from "../../../features/proxies/proxy-checks";

/** Keeps connection checks available across the proxy section. */
export default function ProxiesLayout({ children }: { children: ReactNode }) {
  return <ProxyChecksProvider>{children}</ProxyChecksProvider>;
}
