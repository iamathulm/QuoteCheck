import type { FieldValue, FormField } from "./types";

type Field = {
  name: FormField;
  label: string;
  min?: number;
  max?: number;
  choices?: string[];
};

/** The form's fields, with the limits the backend enforces. */
export const FIELDS: Field[] = [
  { name: "driver_age", label: "Driver's age", min: 16, max: 100 },
  { name: "years_licensed", label: "Years licensed", min: 0, max: 84 },
  { name: "accidents_3y", label: "Accidents in 3 years", min: 0, max: 20 },
  { name: "citations_3y", label: "Citations in 3 years", min: 0, max: 20 },
  { name: "annual_miles", label: "Miles a year", min: 0, max: 200000 },
  {
    name: "vehicle_use",
    label: "Vehicle use",
    choices: ["personal", "commute", "business"],
  },
  { name: "vehicle_value", label: "Vehicle value", min: 1 },
  {
    name: "coverage",
    label: "Coverage",
    choices: ["basic", "balanced", "enhanced"],
  },
];

export const fieldLabel = (name: FormField) =>
  FIELDS.find((field) => field.name === name)?.label ?? name;

/** Blank stays blank: it must never be sent as 0. */
export function fieldValue(name: FormField, text: string): FieldValue | null {
  const trimmed = text.trim();
  if (trimmed === "") return null;
  const field = FIELDS.find((item) => item.name === name);
  return field?.choices ? trimmed : Number(trimmed);
}
