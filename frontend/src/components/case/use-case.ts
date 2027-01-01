"use client";

import { useCallback, useEffect, useState } from "react";

import { ApiError, getCase } from "@/lib/api";
import type { CaseDetail } from "@/lib/types";

/** The case, read again each ``pollMs`` for as long as it is running. */
export function useCase(id: string, pollMs = 1000) {
  const [detail, setDetail] = useState<CaseDetail | null>(null);
  const [error, setError] = useState("");
  // Bumped to start reading again after an action changes the case.
  const [round, setRound] = useState(0);

  useEffect(() => {
    let current = true;
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function read() {
      let again = false;
      try {
        const next = await getCase(id);
        if (!current) return;
        setDetail(next);
        setError("");
        again = next.status === "RUNNING";
      } catch (problem) {
        if (!current) return;
        setError((problem as Error).message);
        // A refusal will not change by asking again. A lost connection may.
        again = (problem as ApiError).status === 0;
      }
      if (again) timer = setTimeout(read, pollMs);
    }

    read();
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [id, pollMs, round]);

  const reload = useCallback(() => setRound((n) => n + 1), []);
  return { detail, error, reload };
}
