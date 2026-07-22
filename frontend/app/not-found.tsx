import { AppShell } from "@/components/layout/app-shell";
import Link from "next/link";
export default function NotFound() { return <AppShell><section className="empty"><h1>Resource not found</h1>
  <p>The requested project or session does not exist, or its identifier is invalid.</p>
  <Link className="button" href="/">Back to projects</Link>
</section></AppShell>; }
