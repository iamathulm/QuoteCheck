"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { OutcomeBadge, StatusBadge } from "@/components/badges/badges";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { listCases } from "@/lib/api";
import type { CaseStatus, CaseSummary } from "@/lib/types";

const FILTERS: [string, CaseStatus | undefined][] = [
  ["All", undefined],
  ["Running", "RUNNING"],
  ["Needs information", "AWAITING_INFO"],
  ["Needs review", "AWAITING_REVIEW"],
  ["Approved", "APPROVED"],
  ["Declined", "DECLINED"],
];

type Result = {
  status?: CaseStatus;
  cases: CaseSummary[];
  error: string;
};

export default function CasesPage() {
  const [status, setStatus] = useState<CaseStatus | undefined>();
  const [result, setResult] = useState<Result | null>(null);

  useEffect(() => {
    let current = true;
    listCases(status)
      .then((cases) => current && setResult({ status, cases, error: "" }))
      .catch(
        (problem: Error) =>
          current && setResult({ status, cases: [], error: problem.message }),
      );
    return () => {
      current = false;
    };
  }, [status]);

  // Until the new answer arrives, the old one belongs to another filter.
  const shown = result && result.status === status ? result : null;

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-4">
      <div role="group" aria-label="Status" className="flex flex-wrap gap-2">
        {FILTERS.map(([label, value]) => (
          <Button
            key={label}
            size="sm"
            variant={status === value ? "default" : "outline"}
            aria-pressed={status === value}
            onClick={() => setStatus(value)}
          >
            {label}
          </Button>
        ))}
      </div>

      {!shown ? (
        <p className="text-sm text-muted-foreground">Loading…</p>
      ) : shown.error ? (
        <p role="alert" className="text-sm text-destructive">
          {shown.error}
        </p>
      ) : shown.cases.length === 0 ? (
        <p className="rounded-xl border border-border/90 bg-card p-8 text-center text-sm text-muted-foreground">
          No cases to show.
        </p>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-border/90 bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Applicant</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Rules said</TableHead>
                <TableHead>Submitted by</TableHead>
                <TableHead>Updated</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {shown.cases.map((item) => (
                <TableRow key={item.id}>
                  <TableCell>
                    <Link
                      href={`/cases/${item.id}`}
                      className="font-mono font-medium text-foreground underline-offset-4 hover:underline"
                    >
                      {item.applicant_ref}
                    </Link>
                  </TableCell>
                  <TableCell>
                    <StatusBadge status={item.status} />
                  </TableCell>
                  <TableCell>
                    {item.outcome && <OutcomeBadge outcome={item.outcome} />}
                  </TableCell>
                  <TableCell>{item.created_by}</TableCell>
                  <TableCell className="text-muted-foreground">
                    {new Date(item.updated_at).toLocaleString()}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
