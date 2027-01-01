import { Download } from "lucide-react";
import { useId } from "react";

import { RiskBadge } from "@/components/badges/badges";
import { Button } from "@/components/ui/button";
import { fieldLabel, FIELDS } from "@/lib/fields";
import type { CheckedFinding, DecisionRecord, RuleHit } from "@/lib/types";

// Everything here is rendered as text. Notes, claims and quotes come from people
// or a model, so none of it may ever be treated as HTML.

const when = (at: string) => new Date(at).toLocaleString();

function Section({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  const id = useId();
  return (
    <section
      aria-labelledby={id}
      className="rounded-xl border border-border/90 bg-card p-4"
    >
      <h3 id={id} className="mb-2 text-sm font-semibold">
        {title}
      </h3>
      <div className="flex flex-col gap-1.5 text-sm text-muted-foreground">
        {children}
      </div>
    </section>
  );
}

const None = () => <p>None.</p>;

function Rules({ hits, points }: { hits: RuleHit[]; points?: boolean }) {
  return hits.map((hit) => (
    <p key={hit.rule_id} className="flex gap-3">
      <span className="shrink-0 font-mono text-xs leading-5 text-foreground">
        {hit.rule_id}
        {points && ` +${hit.points}`}
      </span>
      <span>{hit.explanation}</span>
    </p>
  ));
}

function Findings({ items }: { items: CheckedFinding[] }) {
  if (items.length === 0) return <None />;
  return items.map(({ finding, verdict, origin }) => (
    <article
      key={finding.id}
      className="rounded-lg border border-border/60 p-3"
    >
      <p className="font-medium text-foreground">{finding.claim}</p>
      <p className="text-xs">
        {finding.severity}, raised by the {origin}
      </p>
      {finding.evidence.map((evidence, index) => (
        <blockquote
          key={index}
          className="mt-2 border-l-2 border-border pl-3 text-xs"
        >
          <span className="font-mono">
            {evidence.ref === evidence.source
              ? evidence.source
              : `${evidence.source} ${evidence.ref}`}
          </span>
          : “{evidence.quote}”
        </blockquote>
      ))}
      <p className="mt-2 text-xs">
        Critic: {verdict.verdict.replace("_", " ")}. {verdict.reason}
      </p>
    </article>
  ));
}

export function RecordView({ record }: { record: DecisionRecord }) {
  const { risk, usage } = record;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm text-muted-foreground">
          {record.closed_by && record.closed_at
            ? `Closed by ${record.closed_by} on ${when(record.closed_at)}`
            : "Not closed yet"}
        </p>
        <Button asChild variant="outline" size="sm">
          <a
            href={`/api/backend/cases/${encodeURIComponent(record.case_id)}/record.md`}
            download
          >
            <Download aria-hidden="true" />
            Download as Markdown
          </a>
        </Button>
      </div>

      {record.failure && (
        <p role="alert" className="text-sm text-[var(--risk-high)]">
          A step failed, so a person must decide. {record.failure}
        </p>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Section title="Rules that decided">
          {record.rules.length ? <Rules hits={record.rules} /> : <None />}
        </Section>
        <Section title="Risk">
          {risk ? (
            <>
              <p className="flex items-center gap-2">
                <RiskBadge tier={risk.tier} />
                {risk.points} points
              </p>
              <Rules hits={risk.hits} points />
            </>
          ) : (
            <p>Not scored.</p>
          )}
        </Section>
      </div>

      <Section title="Findings">
        <Findings items={record.findings} />
      </Section>
      {record.dropped.length > 0 && (
        <Section title="Dropped findings">
          <p className="text-xs">
            The critic rejected these. They did not count towards the decision.
          </p>
          <Findings items={record.dropped} />
        </Section>
      )}
      {record.unchecked.length > 0 && (
        <Section title="Findings the critic did not check">
          {record.unchecked.map((finding) => (
            <p key={finding.id}>
              {finding.claim} ({finding.severity})
            </p>
          ))}
        </Section>
      )}

      {record.outcome === "REFER" && (
        <Section title="What would change this">
          {record.no_changes_reason && <p>{record.no_changes_reason}</p>}
          {record.changes.map((changes, index) => (
            <p key={index}>
              {changes
                .map(
                  (change) =>
                    `${fieldLabel(change.field)} from ${change.current} to ${change.needed}`,
                )
                .join(" and ")}
            </p>
          ))}
        </Section>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Section title="Quote">
          <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1">
            {FIELDS.map(({ name, label }) => (
              <div key={name} className="contents">
                <dt>{label}</dt>
                <dd className="text-foreground">
                  {record.form[name] ?? "blank"}
                  {record.filled_from_note.includes(name) && " (from the note)"}
                </dd>
              </div>
            ))}
          </dl>
        </Section>
        <Section title="Broker's note">
          <p className="whitespace-pre-wrap">{record.broker_note || "None."}</p>
        </Section>
      </div>

      {record.conflicts.length > 0 && (
        <Section title="Disagreements between note and form">
          {record.conflicts.map((conflict, index) => (
            <p key={index}>
              {fieldLabel(conflict.field)}: form says{" "}
              {conflict.form_value ?? "blank"}, note says {conflict.note_value}{" "}
              (“{conflict.quote}”)
            </p>
          ))}
        </Section>
      )}
      {record.amendments.length > 0 && (
        <Section title="Changed after submitting">
          {record.amendments.map((amendment, index) => (
            <p key={index}>
              {fieldLabel(amendment.field)} from {amendment.before ?? "blank"}{" "}
              to {amendment.after}, by {amendment.by}
            </p>
          ))}
        </Section>
      )}
      {record.reviews.length > 0 && (
        <Section title="Reviews">
          {record.reviews.map((review, index) => (
            <p key={index}>
              {review.reviewer}: {review.action.replace("_", " ")} on{" "}
              {when(review.at)}.{" "}
              {review.note || review.fields.map(fieldLabel).join(", ")}
            </p>
          ))}
        </Section>
      )}

      {record.ai_summary && (
        <Section title="AI-written summary (not the reason for the decision)">
          <p className="whitespace-pre-wrap">{record.ai_summary}</p>
        </Section>
      )}
      <p className="font-mono text-[11px] text-muted-foreground">
        {record.model} · prompt {record.prompt_version} · {usage.requests} model
        requests · {usage.tool_calls} tool calls · {usage.input_tokens} tokens
        in, {usage.output_tokens} out · {usage.seconds} s
        {record.trace_id && ` · trace ${record.trace_id}`}
      </p>
    </div>
  );
}
