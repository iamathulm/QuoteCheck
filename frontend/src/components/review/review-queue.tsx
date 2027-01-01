"use client";

import { useCallback, useEffect, useState } from "react";

import { useUser } from "@/components/layout/user-context";
import { listCases } from "@/lib/api";
import type { CaseSummary } from "@/lib/types";

import { ReviewCard } from "./review-card";

function Waiting() {
  const [cases, setCases] = useState<CaseSummary[] | null>(null);
  const [error, setError] = useState("");
  const [round, setRound] = useState(0);
  const reload = useCallback(() => setRound((n) => n + 1), []);

  useEffect(() => {
    let current = true;
    listCases("AWAITING_REVIEW")
      .then((next) => {
        if (!current) return;
        setCases(next);
        setError("");
      })
      .catch((problem: Error) => current && setError(problem.message));
    return () => {
      current = false;
    };
  }, [round]);

  if (error) {
    return (
      <p role="alert" className="text-sm text-destructive">
        {error}
      </p>
    );
  }
  if (!cases) {
    return <p className="text-sm text-muted-foreground">Loading…</p>;
  }
  if (cases.length === 0) {
    return (
      <p className="rounded-xl border border-border/90 bg-card p-8 text-center text-sm text-muted-foreground">
        Nothing is waiting for review.
      </p>
    );
  }
  return (
    <ul className="flex flex-col gap-3">
      {cases.map((summary) => (
        <ReviewCard key={summary.id} summary={summary} onDone={reload} />
      ))}
    </ul>
  );
}

export function ReviewQueue() {
  // The server refuses a broker's review anyway. This only says so sooner.
  if (useUser().role !== "underwriter") {
    return (
      <p className="text-sm text-muted-foreground">
        Only an underwriter can review cases.
      </p>
    );
  }
  return (
    <div className="mx-auto max-w-5xl">
      <Waiting />
    </div>
  );
}
