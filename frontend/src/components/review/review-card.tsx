"use client";

import { ChevronDown, ChevronRight } from "lucide-react";
import { useState } from "react";

import { StatusBadge } from "@/components/badges/badges";
import { RecordView } from "@/components/case/record-view";
import { useCase } from "@/components/case/use-case";
import { type ApiError, reviewCase } from "@/lib/api";
import type { CaseSummary, FormField, ReviewAction } from "@/lib/types";

import { ReviewActions } from "./review-actions";

function Opened({ id, onDone }: { id: string; onDone: () => void }) {
  const { detail, error, reload } = useCase(id);
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);

  async function act(action: ReviewAction, note: string, fields: FormField[]) {
    if (!detail) return;
    setBusy(true);
    setProblem("");
    try {
      // The version on screen, so nobody decides on something they have not seen.
      await reviewCase(id, {
        action,
        note,
        fields,
        version: detail.version,
      });
      onDone();
    } catch (failure) {
      setProblem((failure as Error).message);
      if ((failure as ApiError).status === 409) reload();
    }
    setBusy(false);
  }

  return (
    <div className="flex flex-col gap-4 border-t border-border p-4">
      {(problem || error) && (
        <p role="alert" className="text-sm text-destructive">
          {problem || error}
        </p>
      )}
      {!detail ? (
        !error && <p className="text-sm text-muted-foreground">Loading…</p>
      ) : (
        <>
          {detail.status !== "AWAITING_REVIEW" && (
            <p className="flex items-center gap-2 text-sm text-muted-foreground">
              No longer waiting for review
              <StatusBadge status={detail.status} />
            </p>
          )}
          {detail.record && <RecordView record={detail.record} />}
          {detail.status === "AWAITING_REVIEW" && (
            <ReviewActions busy={busy} onAct={act} />
          )}
        </>
      )}
    </div>
  );
}

export function ReviewCard({
  summary,
  onDone,
}: {
  summary: CaseSummary;
  onDone: () => void;
}) {
  const [open, setOpen] = useState(false);
  const Chevron = open ? ChevronDown : ChevronRight;

  return (
    <li className="rounded-xl border border-border/90 bg-card">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className="flex w-full flex-wrap items-center gap-3 p-4 text-left"
      >
        <Chevron className="size-4 text-muted-foreground" aria-hidden="true" />
        <span className="font-mono font-semibold">{summary.applicant_ref}</span>
        <span className="text-xs text-muted-foreground">
          submitted by {summary.created_by} ·{" "}
          {new Date(summary.updated_at).toLocaleString()}
        </span>
      </button>
      {open && <Opened id={summary.id} onDone={onDone} />}
    </li>
  );
}
