import { ChevronRight } from "@gravity-ui/icons";
import Link from "next/link";

/** Links back to the proxy registry. */
export function ProxyBreadcrumb({ title }: { title: string }) {
  const linkStyle = "font-medium text-slate-600 hover:text-blue-700 hover:underline";
  return (
    <nav aria-label="Breadcrumb" className="text-sm">
      <ol className="flex min-w-0 items-center gap-2">
        <li><Link href="/proxies" className={linkStyle}>Proxies</Link></li>
        <li aria-hidden="true"><ChevronRight className="size-4 text-slate-400" /></li>
        <li aria-current="page" className="truncate font-medium">{title}</li>
      </ol>
    </nav>
  );
}
