"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { FIELDS } from "@/lib/fields";
import type { FormField, ReviewAction } from "@/lib/types";

export function ReviewActions({
  busy,
  onAct,
}: {
  busy: boolean;
  onAct: (action: ReviewAction, note: string, fields: FormField[]) => void;
}) {
  const [note, setNote] = useState("");
  const [fields, setFields] = useState<FormField[]>([]);

  const toggle = (name: FormField) =>
    setFields((current) =>
      current.includes(name)
        ? current.filter((field) => field !== name)
        : [...current, name],
    );

  return (
    <div className="flex flex-col gap-4 rounded-xl border border-border bg-muted/20 p-4">
      <div className="flex flex-col gap-2">
        <Label htmlFor="review-note">Note</Label>
        <textarea
          id="review-note"
          rows={3}
          maxLength={2000}
          value={note}
          onChange={(event) => setNote(event.target.value)}
          className="w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm outline-none focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50"
        />
        <span className="text-xs text-muted-foreground">
          Needed to decline.
        </span>
      </div>

      <fieldset className="flex flex-wrap gap-x-4 gap-y-2">
        <legend className="mb-2 text-sm font-medium">
          Information to ask the broker for
        </legend>
        {FIELDS.map(({ name, label }) => (
          <label key={name} className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={fields.includes(name)}
              onChange={() => toggle(name)}
            />
            {label}
          </label>
        ))}
      </fieldset>

      <div className="flex flex-wrap gap-2">
        <Button disabled={busy} onClick={() => onAct("approve", note, [])}>
          Approve
        </Button>
        <Button
          variant="destructive"
          disabled={busy || note.trim() === ""}
          onClick={() => onAct("decline", note, [])}
        >
          Decline
        </Button>
        <Button
          variant="outline"
          disabled={busy || fields.length === 0}
          onClick={() => onAct("request_info", note, fields)}
        >
          Request information
        </Button>
      </div>
    </div>
  );
}
