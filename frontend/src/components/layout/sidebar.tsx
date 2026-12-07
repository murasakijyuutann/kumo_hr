"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { cn } from "@/lib/utils";

import en from "../../../messages/en.json";
import { navSections } from "./nav-config";

export function Sidebar() {
  const pathname = usePathname();

  return (
    <nav className="w-40 shrink-0 bg-sidebar px-3 py-5 text-sm text-sidebar-foreground">
      {navSections.map((section, index) => (
        <ul key={index} className="mb-3 space-y-1 border-b border-sidebar-border pb-3">
          {section.map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  aria-current={active ? "page" : undefined}
                  className={cn(
                    "block rounded-md px-3 py-2 hover:bg-sidebar-accent",
                    active && "bg-sidebar-accent font-semibold text-sidebar-accent-foreground",
                  )}
                >
                  {en.nav[item.labelKey]}
                </Link>
              </li>
            );
          })}
        </ul>
      ))}
    </nav>
  );
}