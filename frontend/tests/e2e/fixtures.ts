import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import path from "node:path";
import { test as base } from "@playwright/test";

type Scenario = "passing" | "contradiction";
type SeedResult = {
  scenario: Scenario;
  project_id: string;
  agent_id: string;
  session_id: string;
  status: string;
  event_count: number;
};
type SeededSessions = Record<Scenario, SeedResult>;

function seedScenario(scenario: Scenario, namespace: string): SeedResult {
  const backendRoot = path.resolve(process.cwd(), "..", "backend");
  const apiBaseUrl =
    process.env.PLAYWRIGHT_API_BASE_URL ?? "http://localhost:8000";
  const output = execFileSync(
    "uv",
    [
      "run",
      "python",
      "-m",
      "simulator",
      "run",
      "--scenario",
      scenario,
      "--namespace",
      namespace,
      "--base-url",
      apiBaseUrl,
    ],
    { cwd: backendRoot, encoding: "utf8" },
  );
  const result = JSON.parse(output) as SeedResult;
  if (result.scenario !== scenario || result.event_count !== 12) {
    throw new Error(
      "Simulator seed for " + scenario + " returned an unexpected result: " + output,
    );
  }
  return result;
}

export const test = base.extend<{ seededSessions: SeededSessions }>({
  seededSessions: async ({}, provideFixture, testInfo) => {
    const identity = [
      testInfo.project.name,
      testInfo.workerIndex,
      testInfo.retry,
      ...testInfo.titlePath,
    ].join(":");
    const suffix = createHash("sha256").update(identity).digest("hex").slice(0, 12);
    const namespace =
      "playwright-" + testInfo.project.name + "-" + testInfo.workerIndex + "-" + suffix;
    await provideFixture({
      passing: seedScenario("passing", namespace),
      contradiction: seedScenario("contradiction", namespace),
    });
  },
});

export { expect } from "@playwright/test";
