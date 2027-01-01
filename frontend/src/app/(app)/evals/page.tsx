"use client";

import { useEffect, useState } from "react";

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { getEvals } from "@/lib/api";
import type { ArmReport, EvalReport, Rate } from "@/lib/types";

const ARMS: [string, string][] = [
  ["workflow", "Workflow with critic"],
  ["single", "Single agent"],
];

type RateKey = {
  [K in keyof ArmReport]: ArmReport[K] extends Rate ? K : never;
}[keyof ArmReport];

// False approvals first: approving what should have been looked at costs most.
const RATES: [RateKey, string][] = [
  ["false_approvals", "False approvals (lower is better)"],
  ["correct_decisions", "Correct decisions"],
  ["correct_rules", "Correct rules"],
  ["correct_facts", "Correct facts from the note"],
  ["findings_found", "Expected findings found"],
  ["expected_tools", "Expected tools used"],
  ["failures", "Failed runs (lower is better)"],
];

const percent = (value: number) => Math.round(value * 100);

function RateCell({ value }: { value: Rate }) {
  if (value.rate === null) return <TableCell>none</TableCell>;
  return (
    <TableCell>
      <span className="font-mono">
        {value.successes} of {value.total} ({percent(value.rate)}%)
      </span>
      <span className="block text-xs text-muted-foreground">
        95%: {percent(value.low)}–{percent(value.high)}%
      </span>
    </TableCell>
  );
}

const COSTS: [string, (arm: ArmReport) => string][] = [
  ["Model requests", (arm) => arm.requests.toLocaleString("en")],
  [
    "Tokens in and out",
    (arm) => (arm.input_tokens + arm.output_tokens).toLocaleString("en"),
  ],
  [
    "Cost at paid prices",
    (arm) =>
      arm.cost_usd === null ? "unknown" : `$${arm.cost_usd.toFixed(4)}`,
  ],
  [
    "Median seconds a case",
    (arm) =>
      arm.seconds_median === null ? "unknown" : arm.seconds_median.toFixed(1),
  ],
];

function Report({ report }: { report: EvalReport }) {
  const arms = ARMS.filter(([key]) => report.arms[key]);
  const cases = new Set(report.cases.map((item) => item.case_id)).size;

  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-4">
      <p className="text-sm text-muted-foreground">
        {cases} cases held back from development, all made up. Model{" "}
        <span className="font-mono">{report.model}</span>, prompt version{" "}
        {report.prompt_version}, run on{" "}
        {new Date(report.created_at).toLocaleDateString()}.
      </p>
      {report.status !== "COMPLETE" && (
        <p className="rounded-md border border-[var(--risk-medium)]/40 p-3 text-sm text-[var(--risk-medium)]">
          Incomplete: {report.runs_done} of {report.runs_planned} runs are done.
        </p>
      )}

      <div className="overflow-x-auto rounded-xl border border-border/90 bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Measure</TableHead>
              {arms.map(([key, label]) => (
                <TableHead key={key}>{label}</TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {RATES.map(([measure, label]) => (
              <TableRow key={measure}>
                <TableCell className="font-medium">{label}</TableCell>
                {arms.map(([key]) => (
                  <RateCell key={key} value={report.arms[key][measure]} />
                ))}
              </TableRow>
            ))}
            {COSTS.map(([label, show]) => (
              <TableRow key={label}>
                <TableCell className="font-medium">{label}</TableCell>
                {arms.map(([key]) => (
                  <TableCell key={key} className="font-mono">
                    {show(report.arms[key])}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      <section className="rounded-xl border border-border/90 bg-card p-4">
        <h2 className="mb-2 text-sm font-semibold">Read with care</h2>
        <ul className="list-disc space-y-1 pl-5 text-sm text-muted-foreground">
          {report.limitations.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      </section>
    </div>
  );
}

export default function EvalsPage() {
  const [report, setReport] = useState<EvalReport | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let current = true;
    getEvals()
      .then((next) => current && setReport(next))
      .catch((problem: Error) => current && setError(problem.message));
    return () => {
      current = false;
    };
  }, []);

  if (error) {
    return (
      <p role="alert" className="text-sm text-destructive">
        {error}
      </p>
    );
  }
  if (!report) {
    return <p className="text-sm text-muted-foreground">Loading…</p>;
  }
  return <Report report={report} />;
}
