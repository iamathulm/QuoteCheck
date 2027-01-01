"use client";

import {
  ClipboardList,
  FlaskConical,
  House,
  LogOut,
  PenLine,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import { cn } from "@/lib/utils";

import { useUser } from "./user-context";

const items = [
  { href: "/new-quote", label: "New quote", icon: PenLine },
  { href: "/cases", label: "Cases", icon: ClipboardList },
  { href: "/review", label: "Review", icon: UserCheck, role: "underwriter" },
  { href: "/evals", label: "Evals", icon: FlaskConical },
];

const plain =
  "flex items-center gap-2.5 rounded-md border border-sidebar-border bg-sidebar-accent/40 px-2.5 py-1.5 text-[13px] font-medium text-sidebar-foreground transition-colors hover:bg-sidebar-accent hover:text-foreground";

export function Sidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const { role } = useUser();

  async function signOut() {
    await fetch("/api/session", { method: "DELETE" });
    router.replace("/login");
  }

  return (
    <aside className="z-40 flex flex-col border-b border-sidebar-border bg-sidebar md:fixed md:inset-y-0 md:left-0 md:w-56 md:border-r md:border-b-0">
      <div className="flex h-14 items-center gap-2.5 border-b border-sidebar-border px-5">
        <div className="flex size-7 items-center justify-center rounded bg-primary/15">
          <ShieldCheck className="size-4 text-primary" />
        </div>
        <span className="text-[13px] font-semibold text-foreground">
          QuoteCheck
        </span>
      </div>

      <nav
        aria-label="App"
        className="flex flex-wrap gap-0.5 px-3 py-2 md:flex-1 md:flex-col md:flex-nowrap md:py-4"
      >
        {items
          .filter((item) => !item.role || item.role === role)
          .map(({ href, label, icon: Icon }) => {
            const active = pathname === href || pathname.startsWith(`${href}/`);
            return (
              <Link
                key={href}
                href={href}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "group flex items-center gap-2.5 rounded-md px-2.5 py-1.5 text-[13px] font-medium transition-colors",
                  active
                    ? "bg-sidebar-accent text-foreground"
                    : "text-sidebar-foreground hover:bg-sidebar-accent/50 hover:text-foreground",
                )}
              >
                <Icon className="size-4 shrink-0" aria-hidden="true" />
                {label}
              </Link>
            );
          })}
      </nav>

      <div className="flex gap-2 px-3 pb-3 md:flex-col">
        <button type="button" onClick={signOut} className={plain}>
          <LogOut className="size-4 shrink-0" aria-hidden="true" />
          Sign out
        </button>
        <Link href="/" className={plain}>
          <House className="size-4 shrink-0" aria-hidden="true" />
          Start page
        </Link>
      </div>
    </aside>
  );
}
