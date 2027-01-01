"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { EXAMPLES, type Example } from "@/components/quote/examples";
import { FieldInput } from "@/components/quote/field-input";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { submitCase } from "@/lib/api";
import { FIELDS, fieldValue } from "@/lib/fields";
import type { FormField, QuoteForm } from "@/lib/types";

const NOTE_LIMIT = 4000;

export default function NewQuotePage() {
  const router = useRouter();
  const [applicant, setApplicant] = useState("");
  const [values, setValues] = useState<Partial<Record<FormField, string>>>({});
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function load(example: Example) {
    setApplicant(example.applicant_ref);
    setValues(example.values);
    setNote(example.note);
    setError("");
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const form: QuoteForm = { applicant_ref: applicant.trim() };
    for (const { name } of FIELDS) {
      form[name] = fieldValue(name, values[name] ?? "");
    }
    try {
      const { id } = await submitCase({ form, broker_note: note });
      router.push(`/cases/${id}`);
    } catch (problem) {
      setError((problem as Error).message);
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-4">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-sm text-muted-foreground">Load example:</span>
        {EXAMPLES.map((example) => (
          <Button
            key={example.name}
            type="button"
            variant="outline"
            size="sm"
            onClick={() => load(example)}
          >
            {example.name}
          </Button>
        ))}
      </div>

      <Card>
        <CardContent>
          <form onSubmit={submit} className="flex flex-col gap-5">
            <div className="flex flex-col gap-2">
              <Label htmlFor="applicant_ref">Applicant reference</Label>
              <Input
                id="applicant_ref"
                required
                maxLength={100}
                value={applicant}
                onChange={(event) => setApplicant(event.target.value)}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              {FIELDS.map(({ name }) => (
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

            <div className="flex flex-col gap-2">
              <Label htmlFor="broker_note">Broker&apos;s note</Label>
              <textarea
                id="broker_note"
                rows={5}
                maxLength={NOTE_LIMIT}
                value={note}
                onChange={(event) => setNote(event.target.value)}
                className="animated-border w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm outline-none focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50"
              />
              <span className="self-end font-mono text-xs text-muted-foreground">
                {note.length} / {NOTE_LIMIT}
              </span>
            </div>

            {error && (
              <p role="alert" className="text-sm text-destructive">
                {error}
              </p>
            )}
            <Button type="submit" disabled={busy || applicant.trim() === ""}>
              Check this quote
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
