"use client";

import { OutcomeBadge, StatusBadge } from "@/components/badges/badges";

import { RecordView } from "./record-view";
import { StageTimeline } from "./stage-timeline";
import { useCase } from "./use-case";

export function CaseView({ id, pollMs }: { id: string; pollMs?: number }) {
  const { detail, error } = useCase(id, pollMs);

  if (!detail) {
    return error ? (
      <p role="alert" className="text-sm text-destructive">
        {error}
      </p>
    ) : (
      <p className="text-sm text-muted-foreground">Loading…</p>
    );
  }

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-5">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="font-mono text-lg font-semibold">
          {detail.submission.form.applicant_ref}
        </h2>
        <StatusBadge status={detail.status} />
        {detail.decision && <OutcomeBadge outcome={detail.decision.outcome} />}
        <span className="text-xs text-muted-foreground">
          submitted by {detail.created_by}
        </span>
      </div>
      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
      <StageTimeline detail={detail} />
      {detail.record && <RecordView record={detail.record} />}
    </div>
  );
}
