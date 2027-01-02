"""Explicit QUIC-BOUND Phase 1-5 experiment matrix.

The registry distinguishes implemented/validated capabilities from planned
adapters. It intentionally refuses to label an experiment validated merely
because its name appears in the matrix.
"""
from __future__ import annotations

def build_matrix() -> dict:
    return {
      "schema_version":"1.0.0",
      "project":"QUIC-BOUND",
      "phase_1":{
        "name":"Negative controls and protocol validation",
        "controls":[
          {"id":"endpoint_mismatch","expected":"NO_REUSE","missing_evidence":"INCONCLUSIVE","status":"browser_harness_implemented"},
          {"id":"http2_fallback","expected":"NOT_HTTP3","missing_evidence":"INCONCLUSIVE","status":"browser_harness_implemented"},
          {"id":"certificate_san_mismatch","expected":"NO_REUSE","missing_evidence":"INCONCLUSIVE","status":"scenario_specified"},
          {"id":"http3_unavailable","expected":"NOT_HTTP3","missing_evidence":"INCONCLUSIVE","status":"scenario_specified"},
          {"id":"fresh_process","expected":"NO_REUSE","missing_evidence":"INCONCLUSIVE","status":"validated_phase_0"}
        ]
      },
      "phase_2":{
        "name":"Multi-client and browser instrumentation",
        "clients":[
          {"name":"Chromium","status":"validated_phase_0","evidence":"CDP protocol/connectionId plus decrypted packet evidence"},
          {"name":"Firefox","status":"adapter_required","evidence":"version-pinned HTTP/3 logging and connection correlation"},
          {"name":"curl_http3","status":"capability_probe_required","evidence":"curl build must expose an HTTP/3 backend and negotiated protocol"}
        ]
      },
      "phase_3":{
        "name":"Cross-implementation proxy evaluation",
        "implementations":[
          {"name":"reference-quic-go","status":"validated_phase_0"},
          {"name":"Caddy","status":"capability_probe_required"},
          {"name":"Envoy","status":"capability_probe_required"},
          {"name":"NGINX-QUIC","status":"capability_probe_required"},
          {"name":"HAProxy","status":"capability_probe_required"}
        ]
      },
      "phase_4":{
        "name":"Multi-tenant topology and routing evaluation",
        "tenant_counts":[2,3,5,10],
        "routing_modes":["per_request_authority","host_based","connection_scoped_fault"],
        "backend_topologies":["dedicated_backend_per_tenant","shared_backend_with_tenant_identity"],
        "request_classes":["GET","POST","concurrent_streams"],
        "status":"matrix_defined_harness_extension_required"
      },
      "phase_5":{
        "name":"QUIC connection lifecycle evaluation",
        "lifecycle":[
          {"id":"cid_rotation","status":"instrumentation_required"},
          {"id":"path_migration","status":"instrumentation_required"},
          {"id":"nat_rebinding","status":"instrumentation_required"},
          {"id":"connection_reestablishment","status":"instrumentation_required"}
        ],
        "status":"instrumentation_required"
      }
    }

def validate_matrix(matrix: dict) -> list[str]:
    errors=[]
    if matrix.get("schema_version") != "1.0.0": errors.append("unsupported schema_version")
    for phase in ("phase_1","phase_2","phase_3","phase_4","phase_5"):
        if phase not in matrix: errors.append(f"missing {phase}")
    controls=matrix.get("phase_1",{}).get("controls",[])
    ids=[x.get("id") for x in controls]
    if len(ids) != len(set(ids)): errors.append("duplicate Phase 1 control IDs")
    for control in controls:
        if control.get("missing_evidence") != "INCONCLUSIVE": errors.append(f"{control.get('id')}: missing evidence must fail closed")
    counts=matrix.get("phase_4",{}).get("tenant_counts",[])
    if counts != sorted(set(counts)) or not counts: errors.append("tenant_counts must be unique and ascending")
    return errors


def expand_phase4_matrix() -> list[dict]:
    """Expand the Phase 4 tenant/routing/topology/request dimensions (72 cases)."""
    phase=build_matrix()["phase_4"]
    rows=[]
    for tenants in phase["tenant_counts"]:
        for routing in phase["routing_modes"]:
            for topology in phase["backend_topologies"]:
                for request_class in phase["request_classes"]:
                    rows.append({
                        "scenario_id": f"p4-t{tenants}-{routing}-{topology}-{request_class}".replace("_","-"),
                        "tenant_count": tenants,
                        "routing_mode": routing,
                        "backend_topology": topology,
                        "request_class": request_class,
                        "requires_live_execution": True,
                        "classification_policy": "INCONCLUSIVE unless request, route, backend and response evidence are all present",
                    })
    return rows

def main() -> int:
    import argparse, json
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output")
    args=parser.parse_args()
    value=build_matrix()
    errors=validate_matrix(value)
    if errors: raise SystemExit("; ".join(errors))
    rendered=json.dumps(value,indent=2,sort_keys=True)+"\n"
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(rendered,encoding="utf-8")
    else: print(rendered,end="")
    return 0

if __name__ == "__main__": raise SystemExit(main())
