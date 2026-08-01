"use client";

import { ErrorState } from "@/components/ui/states";

export default function ErrorPage() {
  return <ErrorState message="The benchmark score could not be loaded safely." />;
}
