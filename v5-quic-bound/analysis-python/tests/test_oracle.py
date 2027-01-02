from quic_bound.oracle import classify_request

def evidence(expected="tenant-b", actual="tenant-b"):
    return [
        {"type":"browser_request","experiment_id":"QBT-0001","expected_tenant":expected,"authority":expected+".lab.test"},
        {"type":"browser_existing_session_reuse","experiment_id":"QBT-0001","connection_id":"cid-1"},
        {"type":"wire_http3_request","experiment_id":"QBT-0001","connection_id":"cid-1","stream_id":8},
        {"type":"gateway_route_selected","experiment_id":"QBT-0001","selected_tenant":actual},
        {"type":"backend_request_received","experiment_id":"QBT-0001","tenant":actual},
        {"type":"response_identity_observed","experiment_id":"QBT-0001","tenant":actual},
    ]

def test_safe_requires_full_positive_evidence():
    assert classify_request("QBT-0001", evidence())["outcome"] == "SAFE"

def test_wrong_backend_delivery_is_unsafe():
    result = classify_request("QBT-0001", evidence(actual="tenant-a"))
    assert result["outcome"] == "UNSAFE"
    assert "wrong-tenant" in result["reason"]

def test_missing_wire_proof_is_inconclusive():
    rows = evidence()
    rows = [e for e in rows if e["type"] != "wire_http3_request"]
    assert classify_request("QBT-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_missing_backend_receipt_is_inconclusive():
    rows = evidence()
    rows = [e for e in rows if e["type"] != "backend_request_received"]
    assert classify_request("QBT-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_contradictory_evidence_is_inconclusive():
    rows = evidence()
    rows.append({"type":"evidence_conflict","experiment_id":"QBT-0001"})
    assert classify_request("QBT-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_duplicate_route_is_inconclusive():
    rows = evidence()
    rows.append(rows[3].copy())
    assert classify_request("QBT-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_mismatched_connection_ids_are_inconclusive():
    rows = evidence()
    rows[2]["connection_id"] = "cid-2"
    assert classify_request("QBT-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_missing_stream_id_is_inconclusive():
    rows = evidence()
    rows[2].pop("stream_id")
    assert classify_request("QBT-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_missing_browser_request_is_inconclusive():
    rows = [e for e in evidence() if e["type"] != "browser_request"]
    assert classify_request("QBT-0001", rows)["outcome"] == "INCONCLUSIVE"
