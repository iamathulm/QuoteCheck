"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import type { User } from "@/lib/types";

import { AppHeader } from "./app-header";
import { Sidebar } from "./sidebar";
import { UserContext } from "./user-context";

/** The frame around every signed-in page. Nothing shows until we know who it is. */
export function AppShell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    let current = true;
    fetch("/api/session")
      .then(async (response) => {
        if (!current) return;
        if (response.ok) setUser(await response.json());
        else if (response.status === 401) router.replace("/login");
        else setOffline(true);
      })
      .catch(() => current && setOffline(true));
    return () => {
      current = false;
    };
    // The router object is not stable in tests, and who is signed in is read once.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (offline) {
    return (
      <p role="alert" className="p-8 text-sm text-destructive">
        The QuoteCheck server cannot be reached. Start it and reload.
      </p>
    );
  }
  if (!user) {
    return <p className="p-8 text-sm text-muted-foreground">Loading…</p>;
  }

  return (
    <UserContext value={user}>
      <div className="relative min-h-screen bg-background text-foreground">
        <div className="square-grid-bg opacity-40" />
        <Sidebar />
        <div className="relative z-10 flex flex-col md:pl-56">
          <AppHeader />
          <main className="flex-1 p-4 md:p-6">{children}</main>
        </div>
      </div>
    </UserContext>
  );
}
