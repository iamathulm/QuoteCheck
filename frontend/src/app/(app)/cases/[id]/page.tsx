"use client";

import { useParams } from "next/navigation";

import { CaseView } from "@/components/case/case-view";

export default function CasePage() {
  const { id } = useParams<{ id: string }>();
  // Keyed, so moving to another case starts from nothing.
  return <CaseView key={id} id={id} />;
}
