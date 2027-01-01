import type { CaseStatus, Outcome, Tier } from "@/lib/types";
import { cn } from "@/lib/utils";

const green =
  "bg-[var(--risk-low)]/15 text-[var(--risk-low)] border-[var(--risk-low)]/25";
const amber =
  "bg-[var(--risk-medium)]/15 text-[var(--risk-medium)] border-[var(--risk-medium)]/25";
const red =
  "bg-[var(--risk-high)]/15 text-[var(--risk-high)] border-[var(--risk-high)]/25";
const blue =
  "bg-[var(--decision-approve)]/15 text-[var(--decision-approve)] border-[var(--decision-approve)]/25";
const violet =
  "bg-[var(--decision-request)]/15 text-[var(--decision-request)] border-[var(--decision-request)]/25";

function Chip({ label, colour }: { label: string; colour: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded border px-2 py-0.5 text-[11px] font-semibold tracking-wider whitespace-nowrap uppercase",
        colour,
      )}
    >
      {label}
    </span>
  );
}

const statuses: Record<CaseStatus, [string, string]> = {
  RUNNING: ["Running", "border-border bg-muted/40 text-muted-foreground"],
  AWAITING_INFO: ["Needs information", violet],
  AWAITING_REVIEW: ["Needs review", amber],
  APPROVED: ["Approved", green],
  DECLINED: ["Declined", red],
};

export function StatusBadge({ status }: { status: CaseStatus }) {
  const [label, colour] = statuses[status];
  return <Chip label={label} colour={colour} />;
}

const outcomes: Record<Outcome, [string, string]> = {
  AUTO_APPROVE: ["Auto approve", blue],
  REQUEST_INFO: ["Ask the broker", violet],
  REFER: ["Refer", red],
};

export function OutcomeBadge({ outcome }: { outcome: Outcome }) {
  const [label, colour] = outcomes[outcome];
  return <Chip label={label} colour={colour} />;
}

const tiers: Record<Tier, [string, string]> = {
  LOW: ["Low risk", green],
  MEDIUM: ["Medium risk", amber],
  HIGH: ["High risk", red],
};

export function RiskBadge({ tier }: { tier: Tier }) {
  const [label, colour] = tiers[tier];
  return <Chip label={label} colour={colour} />;
}
