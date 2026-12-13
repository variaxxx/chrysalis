"use client";

import { Display, PlugConnection } from "@gravity-ui/icons";
import Link from "next/link";
import { usePathname } from "next/navigation";

const sections = [{ name: "Profiles", href: "/profiles", icon: Display }, { name: "Proxies", href: "/proxies", icon: PlugConnection }];
const navClass = "flex min-h-12 items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-100 aria-[current=page]:bg-blue-50 aria-[current=page]:text-blue-800";

/** Marks the active workspace section on desktop and mobile. */
export function WorkspaceNavigation() {
  const pathname = usePathname();

  return (
    <nav aria-label="Workspace" className="grid grid-cols-2 gap-1.5 md:grid-cols-1">
      {sections.map(({ name, href, icon: Icon }) => (
        <Link key={href} href={href} aria-current={pathname === href || pathname.startsWith(href + "/") ? "page" : undefined} className={navClass}>
          <Icon className="size-5 shrink-0" aria-hidden="true" />
          {name}
        </Link>
      ))}
    </nav>
  );
}
