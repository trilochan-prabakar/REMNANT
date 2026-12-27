"""Command-line entry point."""
import argparse
import json
from pathlib import Path

from .oracle import analyze


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze a REMNANT V4 Research experiment run.")
    parser.add_argument("--scenario", required=True, type=Path)
    parser.add_argument("--results", required=True, type=Path, help="recipient-results.json")
    parser.add_argument("--runner-events", action="append", default=[], type=Path)
    parser.add_argument("--origin-events", action="append", default=[], type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = analyze(args.scenario, args.results, args.runner_events, args.origin_events)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {len(report['results'])} recipient classifications to {args.output}")


if __name__ == "__main__":
    main()
