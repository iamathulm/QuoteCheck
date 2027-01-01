"use client";

import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { FIELDS, fieldLabel } from "@/lib/fields";
import type { FormField } from "@/lib/types";

// A select item cannot have an empty value, so blank needs a stand-in.
const BLANK = "blank";

export function FieldInput({
  name,
  value,
  onChange,
}: {
  name: FormField;
  value: string;
  onChange: (value: string) => void;
}) {
  const field = FIELDS.find((item) => item.name === name)!;
  const label = fieldLabel(name);

  return (
    <div className="flex flex-col gap-2">
      <Label htmlFor={name}>{label}</Label>
      {field.choices ? (
        <Select
          value={value || BLANK}
          onValueChange={(next) => onChange(next === BLANK ? "" : next)}
        >
          <SelectTrigger id={name} className="w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={BLANK}>Not answered</SelectItem>
            {field.choices.map((choice) => (
              <SelectItem key={choice} value={choice}>
                {choice}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      ) : (
        <Input
          id={name}
          type="number"
          min={field.min}
          max={field.max}
          placeholder="Not answered"
          value={value}
          onChange={(event) => onChange(event.target.value)}
        />
      )}
    </div>
  );
}
