import { ArrowRight } from "lucide-react";
import Link from "next/link";
import type { Project } from "@/lib/api/contracts";
import { formatTimestamp, fullTimestamp } from "@/lib/formatting";

export function ProjectChooser({ projects }: { projects: Project[] }) {
  return <ul className="project-list panel" aria-label="Stored projects">{projects.map((project) => <li className="project-row" key={project.id}>
    <div><Link className="project-name" href={`/projects/${project.id}/sessions`}>{project.name}</Link><span className="secondary mono">{project.slug}</span></div>
    <span className="project-description">{project.description || "No description"}</span>
    <time dateTime={project.created_at} title={fullTimestamp(project.created_at)}>{formatTimestamp(project.created_at)}</time>
    <Link className="button" href={`/projects/${project.id}/sessions`}>Sessions <ArrowRight size={14} aria-hidden="true" /></Link>
  </li>)}</ul>;
}
