import type { FormField } from "@/lib/types";

export type Example = {
  name: string;
  applicant_ref: string;
  values: Partial<Record<FormField, string>>;
  note: string;
};

const clean = {
  driver_age: "34",
  years_licensed: "12",
  accidents_3y: "0",
  citations_3y: "0",
  annual_miles: "9000",
  vehicle_use: "commute",
  vehicle_value: "24000",
  coverage: "balanced",
};

/** All made up. */
export const EXAMPLES: Example[] = [
  {
    name: "Clean quote",
    applicant_ref: "EXAMPLE-CLEAN",
    values: clean,
    note: "Renewing customer. Drives to the office and back.",
  },
  {
    name: "Hidden delivery work",
    applicant_ref: "EXAMPLE-DELIVERY",
    values: clean,
    note: "Drives to the office. Mentioned that she delivers parcels at weekends.",
  },
  {
    name: "Missing miles",
    applicant_ref: "EXAMPLE-MILES",
    values: { ...clean, annual_miles: "" },
    note: "New customer, called in by phone.",
  },
];
