"use client";
import { AppShell } from "@/components/layout/app-shell";
import { ErrorState } from "@/components/ui/states";
export default function ErrorPage() { return <AppShell><ErrorState message="The project list could not be retrieved. Confirm the backend and database are available." /></AppShell>; }
