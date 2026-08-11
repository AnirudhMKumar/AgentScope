"""Command-line interface for Phase 6 MVP verification."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, cast

from mvp_verify.clean import run_clean_verification
from mvp_verify.client import MvpVerificationClient, human_summary, run_repeatability
from mvp_verify.evidence import write_evaluation_evidence
from simulator.fixtures import Scenario


def _emit(result: dict[str, Any], output: str | None) -> None:
    serialized = json.dumps(result, indent=2, sort_keys=True)
    if output:
        Path(output).write_text(serialized + "\n", encoding="utf-8")
    print(serialized)


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify the completed AgentScope MVP")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scenario_parser = subparsers.add_parser("scenario")
    scenario_parser.add_argument("--scenario", choices=("passing", "contradiction"), required=True)
    scenario_parser.add_argument("--decision", choices=("accepted", "rejected"))
    scenario_parser.add_argument("--namespace", default="phase6-scenario")
    scenario_parser.add_argument("--base-url", default="http://localhost:8000")
    scenario_parser.add_argument("--output")

    repeat_parser = subparsers.add_parser("repeatability")
    repeat_parser.add_argument("--namespace", default="phase6-repeatability")
    repeat_parser.add_argument("--base-url", default="http://localhost:8000")
    repeat_parser.add_argument("--passing-runs", type=int, default=5)
    repeat_parser.add_argument("--contradiction-runs", type=int, default=5)
    repeat_parser.add_argument("--output")

    clean_parser = subparsers.add_parser("clean")
    clean_parser.add_argument("--project-name")
    clean_parser.add_argument("--diagnostics-dir")
    clean_parser.add_argument("--evidence-output")
    clean_parser.add_argument("--skip-browser", action="store_true")
    clean_parser.add_argument("--output")

    args = parser.parse_args()
    if args.command == "scenario":
        verifier = MvpVerificationClient(args.base_url, args.namespace)
        try:
            result = verifier.run_scenario(
                cast(Scenario, args.scenario),
                decision=args.decision,
            )
        finally:
            verifier.close()
        _emit(result, args.output)
        return
    if args.command == "repeatability":
        if args.passing_runs < 1 or args.contradiction_runs < 1:
            parser.error("repeatability run counts must both be positive")
        result = run_repeatability(
            args.base_url,
            args.namespace,
            args.passing_runs,
            args.contradiction_runs,
        )
        print(human_summary(result), file=sys.stderr)
        _emit(result, args.output)
        return
    result = run_clean_verification(
        project_name=args.project_name,
        run_browser=not args.skip_browser,
        diagnostics_dir=Path(args.diagnostics_dir) if args.diagnostics_dir else None,
    )
    if args.evidence_output:
        write_evaluation_evidence(result, Path(args.evidence_output))
    _emit(result, args.output)


if __name__ == "__main__":
    main()
