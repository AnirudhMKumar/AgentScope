"use client";
import { AppShell } from "@/components/layout/app-shell";
import { ErrorState } from "@/components/ui/states";
export default function ErrorPage() { return <AppShell><ErrorState message="Sessions could not be retrieved. Confirm the backend and PostgreSQL are ready, then retry." /></AppShell>; }
