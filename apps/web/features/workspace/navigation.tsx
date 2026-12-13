"use client";

import { Bars, Display, PlugConnection, Xmark } from "@gravity-ui/icons";
import { Drawer } from "@heroui/react";
import { useEffect, useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";

const sections = [{ name: "Profiles", href: "/profiles", icon: Display }, { name: "Proxies", href: "/proxies", icon: PlugConnection }];
const navClass = "flex min-h-12 items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-700 motion-safe:transition-colors motion-safe:duration-200 hover:bg-slate-100 aria-[current=page]:bg-blue-50 aria-[current=page]:text-blue-800";

/** Marks the active workspace section on desktop and mobile. */
export function WorkspaceNavigation({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();

  return (
    <nav aria-label="Workspace" className="grid gap-1.5">
      {sections.map(({ name, href, icon: Icon }) => (
        <Link key={href} href={href} onNavigate={onNavigate} aria-current={pathname === href || pathname.startsWith(href + "/") ? "page" : undefined} className={navClass}>
          <Icon className="size-5 shrink-0" aria-hidden="true" />
          {name}
        </Link>
      ))}
    </nav>
  );
}

/** Shows the mobile header and slides out the workspace navigation. */
export function MobileWorkspaceNavigation({ signOut }: { signOut: ReactNode }) {
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!open) return;
    const desktop = window.matchMedia("(min-width: 48rem)");
    function closeAtDesktop() {
      if (desktop.matches) setOpen(false);
    }
    closeAtDesktop();
    desktop.addEventListener("change", closeAtDesktop);
    return () => desktop.removeEventListener("change", closeAtDesktop);
  }, [open]);

  return (
    <header className="flex items-center gap-3 border-b border-slate-200/80 bg-white px-4 py-2.5 md:hidden">
      <Drawer isOpen={open} onOpenChange={setOpen}>
        <Drawer.Trigger aria-label="Open menu"
          className="grid size-11 shrink-0 place-items-center rounded-xl bg-slate-100 text-slate-800 hover:bg-slate-200/75">
          <Bars className="size-5" aria-hidden="true" />
        </Drawer.Trigger>
        <span className="text-xl font-semibold">chrysalis</span>
        <Drawer.Backdrop>
          <Drawer.Content placement="left">
            <Drawer.Dialog className="overflow-y-auto bg-white p-5 text-slate-900">
              <Drawer.Header className="mb-5 flex-row items-center justify-between gap-3">
                <Drawer.Heading className="px-3 text-lg font-semibold">Menu</Drawer.Heading>
                <Drawer.CloseTrigger aria-label="Close menu"
                  className="static grid size-10 shrink-0 place-items-center rounded-xl bg-slate-100 text-slate-700 hover:bg-slate-200/75">
                  <Xmark className="size-5" aria-hidden="true" />
                </Drawer.CloseTrigger>
              </Drawer.Header>
              <Drawer.Body className="m-0 grow p-0">
                <WorkspaceNavigation onNavigate={() => setOpen(false)} />
              </Drawer.Body>
              <Drawer.Footer className="mt-auto block pt-5">
                {signOut}
              </Drawer.Footer>
            </Drawer.Dialog>
          </Drawer.Content>
        </Drawer.Backdrop>
      </Drawer>
    </header>
  );
}
