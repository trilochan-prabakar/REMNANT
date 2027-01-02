from quic_bound.matrix import build_matrix, validate_matrix

def test_phase_one_controls_are_explicit_and_fail_closed():
    matrix = build_matrix()
    controls = {x["id"]: x for x in matrix["phase_1"]["controls"]}
    assert controls["endpoint_mismatch"]["expected"] == "NO_REUSE"
    assert controls["http2_fallback"]["expected"] == "NOT_HTTP3"
    assert controls["certificate_san_mismatch"]["expected"] == "NO_REUSE"
    assert controls["http3_unavailable"]["expected"] == "NOT_HTTP3"
    assert all(x["missing_evidence"] == "INCONCLUSIVE" for x in controls.values())

def test_phase_two_does_not_claim_unvalidated_clients():
    matrix = build_matrix()
    clients = {x["name"]: x["status"] for x in matrix["phase_2"]["clients"]}
    assert clients["Chromium"] == "validated_phase_0"
    assert clients["Firefox"] == "adapter_required"
    assert clients["curl_http3"] == "capability_probe_required"

def test_phase_three_proxy_matrix_marks_capability_as_unverified():
    matrix = build_matrix()
    proxies = {x["name"]: x["status"] for x in matrix["phase_3"]["implementations"]}
    assert proxies["reference-quic-go"] == "validated_phase_0"
    assert all(status == "capability_probe_required" for name,status in proxies.items() if name != "reference-quic-go")

def test_phase_four_covers_tenant_scale_and_routing_dimensions():
    matrix = build_matrix()
    assert matrix["phase_4"]["tenant_counts"] == [2,3,5,10]
    assert {"per_request_authority","connection_scoped_fault","host_based"} <= set(matrix["phase_4"]["routing_modes"])

def test_phase_five_lifecycle_dimensions_are_not_assumed_supported():
    matrix = build_matrix()
    ids = {x["id"] for x in matrix["phase_5"]["lifecycle"]}
    assert {"cid_rotation","path_migration","nat_rebinding","connection_reestablishment"} <= ids
    assert all(x["status"] == "instrumentation_required" for x in matrix["phase_5"]["lifecycle"])

def test_matrix_is_structurally_valid():
    assert validate_matrix(build_matrix()) == []
