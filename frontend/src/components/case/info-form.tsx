"use client";

import { useState } from "react";

import { FieldInput } from "@/components/quote/field-input";
import { Button } from "@/components/ui/button";
import { supplyInfo } from "@/lib/api";
import { fieldValue } from "@/lib/fields";
import type { FieldValue, FormField } from "@/lib/types";

/** The broker answers what was asked for, and the case carries on. */
export function InfoForm({
  id,
  fields,
  note,
  onSent,
}: {
  id: string;
  fields: FormField[];
  note?: string;
  onSent: () => void;
}) {
  const [values, setValues] = useState<Partial<Record<FormField, string>>>({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const answers: Partial<Record<FormField, FieldValue>> = {};
  for (const name of fields) {
    const value = fieldValue(name, values[name] ?? "");
    if (value !== null) answers[name] = value;
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await supplyInfo(id, answers);
      onSent();
    } catch (problem) {
      setError((problem as Error).message);
      setBusy(false);
    }
  }

  return (
    <form
      onSubmit={submit}
      className="flex flex-col gap-4 rounded-xl border border-[var(--decision-request)]/40 bg-card p-4"
    >
      <h3 className="text-sm font-semibold">More information is needed</h3>
      {note && (
        <p className="text-sm text-muted-foreground">
          The underwriter wrote: {note}
        </p>
      )}
      <div className="grid gap-4 sm:grid-cols-2">
        {fields.map((name) => (
          <FieldInput
            key={name}
            name={name}
            value={values[name] ?? ""}
            onChange={(value) =>
              setValues((current) => ({ ...current, [name]: value }))
            }
          />
        ))}
      </div>
      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
      <Button
        type="submit"
        className="self-start"
        disabled={busy || Object.keys(answers).length === 0}
      >
        Send answers
      </Button>
    </form>
  );
}
