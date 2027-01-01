import { Check, CircleDashed, Loader2, Minus, X } from "lucide-react";

import type { CaseDetail } from "@/lib/types";
import { cn } from "@/lib/utils";

type State = "done" | "running" | "waiting" | "failed" | "skipped";

const STAGES = [
  { id: "intake", name: "Intake", does: "Reads the broker's note" },
  { id: "investigator", name: "Investigator", does: "Looks for what matters" },
  { id: "critic", name: "Critic", does: "Checks each finding" },
  { id: "rules", name: "Rules", does: "Decide the outcome" },
] as const;

const icons: Record<State, React.ReactNode> = {
  done: <Check className="size-4 text-[var(--risk-low)]" />,
  running: <Loader2 className="size-4 animate-spin" />,
  waiting: <CircleDashed className="size-4 text-muted-foreground" />,
  failed: <X className="size-4 text-[var(--risk-high)]" />,
  skipped: <Minus className="size-4 text-muted-foreground" />,
};

function states(detail: CaseDetail) {
  const produced = {
    intake: detail.extraction,
    investigator: detail.investigation,
    critic: detail.checked,
    rules: detail.decision,
  };
  // A failure reads "<stage>: <reason>".
  const [failedStage, ...reason] = (detail.failure ?? "").split(": ");
  let next = detail.status === "RUNNING";

  return STAGES.map((stage) => {
    let state: State = "skipped";
    let problem = "";
    if (stage.id === failedStage) {
      state = "failed";
      problem = reason.join(": ");
    } else if (produced[stage.id]) {
      state = "done";
    } else if (detail.status === "RUNNING") {
      state = next ? "running" : "waiting";
      next = false;
    }
    const usage = detail.usage.find((item) => item.stage === stage.id);
    return { ...stage, state, problem, usage };
  });
}

export function StageTimeline({ detail }: { detail: CaseDetail }) {
  return (
    <ol className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      {states(detail).map((stage) => (
        <li
          key={stage.id}
          aria-label={stage.name}
          className={cn(
            "flex flex-col gap-1 rounded-xl border border-border/90 p-4",
            stage.state === "done" || stage.state === "running"
              ? "bg-card"
              : "bg-card/50",
          )}
        >
          <div className="flex items-center justify-between">
            <span className="text-sm font-semibold">{stage.name}</span>
            <span aria-hidden="true">{icons[stage.state]}</span>
          </div>
          <span className="text-xs text-muted-foreground">{stage.does}</span>
          <span className="font-mono text-[11px] text-muted-foreground">
            {stage.state}
            {stage.usage &&
              ` · ${stage.usage.seconds.toFixed(1)} s · ${stage.usage.requests} model call${stage.usage.requests === 1 ? "" : "s"}`}
          </span>
          {stage.usage && stage.usage.tool_calls.length > 0 && (
            <span className="font-mono text-[11px] text-muted-foreground">
              tools: {stage.usage.tool_calls.join(", ")}
            </span>
          )}
          {stage.problem && (
            <span className="text-xs text-[var(--risk-high)]">
              {stage.problem}
            </span>
          )}
        </li>
      ))}
    </ol>
  );
}
