"""Command-line entry point for deterministic simulator scenarios."""

import argparse
import json
from typing import cast

from simulator.client import SimulatorClient
from simulator.fixtures import Scenario


def main() -> None:
    parser = argparse.ArgumentParser(description="Run an AgentScope deterministic fixture")
    subparsers = parser.add_subparsers(dest="command", required=True)
    run_parser = subparsers.add_parser("run")
    run_parser.add_argument("--scenario", choices=("passing", "contradiction"), required=True)
    run_parser.add_argument("--base-url", default="http://localhost:8000")
    run_parser.add_argument("--namespace")
    args = parser.parse_args()

    client = SimulatorClient(args.base_url, namespace=args.namespace)
    try:
        summary = client.run(cast(Scenario, args.scenario))
    finally:
        client.close()
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
