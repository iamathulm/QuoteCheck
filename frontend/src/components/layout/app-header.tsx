"use client";

import { usePathname } from "next/navigation";

import { useUser } from "./user-context";

const titles: [string, string][] = [
  ["/new-quote", "New quote"],
  ["/cases/", "Case"],
  ["/cases", "Cases"],
  ["/review", "Review queue"],
  ["/evals", "Eval results"],
];

export function AppHeader() {
  const pathname = usePathname();
  const { name, role } = useUser();
  const title = titles.find(([start]) => pathname.startsWith(start))?.[1];

  return (
    <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-border bg-background/95 px-6 backdrop-blur-sm">
      <h1 className="font-serif text-lg font-normal italic text-foreground">
        {title ?? "QuoteCheck"}
      </h1>
      <span className="rounded border border-border bg-muted/50 px-2.5 py-1 font-mono text-[11px] text-muted-foreground">
        {name} · {role}
      </span>
    </header>
  );
}
