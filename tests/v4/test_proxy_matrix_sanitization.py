from __future__ import annotations

import json

from scripts.v4.run_proxy_matrix import sanitize_canary_values


def test_artifact_sanitizer_hashes_canaries_recursively_without_exporting_raw_values():
    raw = {
        "targets": {
            "proxy": {
                "trials": [{
                    "recipients": [
                        {"origin_canary": "PRISM-CANARY::alice::origin-1"},
                        {"origin_canary": "PRISM-CANARY::bob::origin-2"},
                    ]
                }],
                "control": {"origin_canary": "PRISM-CANARY::alice::origin-3"},
            }
        }
    }
    sanitized = sanitize_canary_values(raw)
    rendered = json.dumps(sanitized)
    assert "PRISM-CANARY::" not in rendered
    assert "origin_canary\"" not in rendered
    assert sanitized["targets"]["proxy"]["trials"][0]["recipients"][0][
        "origin_canary_sha256"
    ]
    assert len(sanitized["targets"]["proxy"]["control"]["origin_canary_sha256"]) == 64
    # The source object remains unchanged for in-process oracle evaluation.
    assert raw["targets"]["proxy"]["trials"][0]["recipients"][0][
        "origin_canary"
    ] == "PRISM-CANARY::alice::origin-1"
