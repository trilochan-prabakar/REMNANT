"""Convert a CI real-proxy matrix artifact into unlabeled observation JSONL."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Sequence

from remnant.v4.reporting.proxy_matrix import (
    import_proxy_matrix,
    render_proxy_observations_jsonl,
)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Extracted v4-proxy-matrix.json")
    parser.add_argument("--output", required=True, help="Destination JSONL file")
    parser.add_argument("--artifact-name", required=True)
    parser.add_argument("--artifact-id", required=True, type=int)
    parser.add_argument("--workflow-run-id", required=True, type=int)
    parser.add_argument("--artifact-sha256", required=True, help="SHA-256 of downloaded artifact ZIP")
    args = parser.parse_args(argv)

    input_path = Path(args.input)
    matrix_sha256 = hashlib.sha256(input_path.read_bytes()).hexdigest()
    source = {
        "artifact_name": args.artifact_name,
        "artifact_id": args.artifact_id,
        "artifact_sha256": args.artifact_sha256,
        "matrix_sha256": matrix_sha256,
        "workflow_run_id": args.workflow_run_id,
    }
    observations = import_proxy_matrix(input_path, source=source)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        render_proxy_observations_jsonl(observations), encoding="utf-8"
    )
    print(json.dumps({
        "output": str(output_path),
        "observation_count": len(observations),
        "valid_observations": sum(item["valid"] for item in observations),
        "invalid_observations": sum(not item["valid"] for item in observations),
        "ground_truth_assigned": 0,
        "classification_counts": {
            label: sum(item["classification"] == label for item in observations)
            for label in ("unsafe", "safe", "inconclusive")
        },
        "scoring_status": "unlabeled_observations_not_included_in_metrics",
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
