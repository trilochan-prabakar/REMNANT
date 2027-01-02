from quic_bound.oracle import classify_request

def evidence(expected="tenant-b", actual="tenant-b"):
    gateway_connection = {
        "type":"gateway_connection_opened",
        "connection_instance_id":"qb-conn-000001",
        "remote_addr":"127.0.0.1:50000",
    }
    return [
        {"type":"browser_request","experiment_id":"QBT-A-0001","expected_tenant":"tenant-a","authority":"tenant-a.lab.test:8443","protocol":"h3","connection_id":"77","remote_ip":"127.0.0.1","remote_port":8443},
        {"type":"browser_request","experiment_id":"QBT-B-0001","expected_tenant":expected,"authority":expected+".lab.test:8443","protocol":"h3","connection_id":"77","remote_ip":"127.0.0.1","remote_port":8443},
        {"type":"browser_existing_session_reuse","experiment_id":"QBT-B-0001","prior_experiment_id":"QBT-A-0001","connection_id":"77"},
        {"type":"wire_http3_request","experiment_id":"QBT-A-0001","authority":"tenant-a.lab.test:8443","connection_id":"127.0.0.1:50000<->127.0.0.1:8443","stream_id":0,"remote_ip":"127.0.0.1","remote_port":8443,"client_ip":"127.0.0.1","client_port":50000},
        {"type":"wire_http3_request","experiment_id":"QBT-B-0001","authority":expected+".lab.test:8443","connection_id":"127.0.0.1:50000<->127.0.0.1:8443","stream_id":4,"remote_ip":"127.0.0.1","remote_port":8443,"client_ip":"127.0.0.1","client_port":50000},
        gateway_connection,
        {"type":"gateway_route_selected","experiment_id":"QBT-A-0001","connection_instance_id":"qb-conn-000001","authority":"tenant-a.lab.test:8443","expected_tenant":"tenant-a","selected_tenant":"tenant-a"},
        {"type":"gateway_route_selected","experiment_id":"QBT-B-0001","connection_instance_id":"qb-conn-000001","authority":expected+".lab.test:8443","expected_tenant":expected,"selected_tenant":actual},
        {"type":"backend_request_received","experiment_id":"QBT-B-0001","tenant":actual},
        {"type":"response_identity_observed","experiment_id":"QBT-B-0001","tenant":actual},
    ]

def test_safe_requires_cross_source_positive_evidence():
    assert classify_request("QBT-B-0001", evidence())["outcome"] == "SAFE"

def test_wrong_backend_delivery_is_unsafe():
    result = classify_request("QBT-B-0001", evidence(actual="tenant-a"))
    assert result["outcome"] == "UNSAFE"
    assert "unintended tenant" in result["reason"]

def test_wrong_backend_without_reuse_proof_is_inconclusive():
    rows = [e for e in evidence(actual="tenant-a") if e["type"] != "wire_http3_request" or e["experiment_id"] != "QBT-B-0001"]
    assert classify_request("QBT-B-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_missing_wire_proof_is_inconclusive():
    rows = [e for e in evidence() if e["type"] != "wire_http3_request" or e["experiment_id"] != "QBT-B-0001"]
    assert classify_request("QBT-B-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_missing_backend_receipt_is_inconclusive():
    rows = [e for e in evidence() if e["type"] != "backend_request_received"]
    assert classify_request("QBT-B-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_contradictory_evidence_is_inconclusive():
    rows = evidence()
    rows.append({"type":"evidence_conflict","experiment_id":"QBT-B-0001"})
    assert classify_request("QBT-B-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_duplicate_route_is_inconclusive():
    rows = evidence()
    rows.append(rows[7].copy())
    assert classify_request("QBT-B-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_mismatched_browser_connection_is_inconclusive():
    rows = evidence()
    rows[2]["connection_id"] = "78"
    assert classify_request("QBT-B-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_missing_stream_id_is_inconclusive():
    rows = evidence()
    rows[4].pop("stream_id")
    assert classify_request("QBT-B-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_missing_prior_browser_event_is_inconclusive():
    rows = [e for e in evidence() if e.get("experiment_id") != "QBT-A-0001" or e["type"] != "browser_request"]
    assert classify_request("QBT-B-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_mismatched_packet_endpoint_is_inconclusive():
    rows = evidence()
    rows[4]["remote_port"] = 8444
    assert classify_request("QBT-B-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_missing_gateway_connection_link_is_inconclusive():
    rows = [e for e in evidence() if e["type"] != "gateway_connection_opened"]
    assert classify_request("QBT-B-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_gateway_route_on_different_connection_is_inconclusive():
    rows = evidence()
    rows[7]["connection_instance_id"] = "qb-conn-000002"
    assert classify_request("QBT-B-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_duplicate_browser_request_is_inconclusive():
    rows = evidence()
    duplicate = next(e for e in rows if e.get("type") == "browser_request" and e.get("experiment_id") == "QBT-B-0001")
    rows.append(duplicate.copy())
    assert classify_request("QBT-B-0001", rows)["outcome"] == "INCONCLUSIVE"

def test_event_arrival_order_does_not_change_decision():
    rows = evidence()
    assert classify_request("QBT-B-0001", rows)["outcome"] == "SAFE"
    assert classify_request("QBT-B-0001", list(reversed(rows)))["outcome"] == "SAFE"
