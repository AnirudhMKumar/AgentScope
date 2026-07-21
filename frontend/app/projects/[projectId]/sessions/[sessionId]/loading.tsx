import { AppShell } from "@/components/layout/app-shell";
import { PageSkeleton } from "@/components/ui/states";
export default function Loading() { return <AppShell><PageSkeleton rows={12} /></AppShell>; }
