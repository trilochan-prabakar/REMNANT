from quic_bound.stress import evaluate

def sample(mode="safe",requests_per_tenant=1,concurrency=10):
    ids=["LEADER"]+[f"{t}-{i}" for t in "abcdefghij" for i in range(1,requests_per_tenant+1)]
    client=[];wire=[];gateway=[];backends=[]
    for n,rid in enumerate(ids):
        tenant="tenant-a" if rid=="LEADER" else "tenant-"+rid.split("-")[0]
        actual="tenant-a" if mode=="fault" else tenant
        client.append({"experiment_id":rid,"authority":tenant+".lab.test:8443","expected_tenant":tenant,"response_tenant":actual,"stream_id":n*4,
            "protocol":"h3","connection_scope":"one_quic_connection","latency_ms":float(n+1),"observed_peak_concurrency":min(concurrency,10*requests_per_tenant)})
        wire.append({"experiment_id":rid,"authority":tenant+".lab.test:8443","client_ip":"127.0.0.1","client_port":50000,"connection_id":"one-path","stream_id":n*4})
        gateway.append({"type":"gateway_route_selected","experiment_id":rid,
            "connection_instance_id":"one-connection","selected_tenant":actual})
        backends.append({"type":"backend_request_received","experiment_id":rid,"tenant":actual})
    gateway.insert(0,{"type":"gateway_connection_opened","connection_instance_id":"one-connection","remote_addr":"127.0.0.1:50000"})
    return client,wire,gateway,backends

def test_safe_concurrent_evidence_passes():
    c,w,g,b=sample()
    r=evaluate(c,w,g,b,"safe",10,1)
    assert r["wrong_tenant_requests"]==0
    assert r["one_quic_connection"] and r["one_gateway_connection"]
    assert r["observed_peak_concurrency"]==10

def test_fault_is_detected_for_every_non_a_follower():
    c,w,g,b=sample("fault",3,25)
    r=evaluate(c,w,g,b,"fault",25,3)
    assert r["wrong_tenant_requests"]==27

def test_missing_wire_event_fails_closed():
    c,w,g,b=sample()
    try:evaluate(c,w[:-1],g,b,"safe",10,1)
    except ValueError as e: assert "wire request set" in str(e)
    else:raise AssertionError("missing wire event accepted")

def test_duplicate_stream_id_fails_closed():
    c,w,g,b=sample();w[-1]["stream_id"]=w[0]["stream_id"]
    try:evaluate(c,w,g,b,"safe",10,1)
    except ValueError as e: assert "unique concurrent streams" in str(e)
    else:raise AssertionError("duplicate stream ID accepted")

def test_client_wire_stream_mismatch_fails_closed():
    c,w,g,b=sample();w[-1]["stream_id"]=999
    try:evaluate(c,w,g,b,"safe",10,1)
    except ValueError as e: assert "stream ID mismatch" in str(e)
    else:raise AssertionError("mismatched client/wire stream ID accepted")

def test_multiple_gateway_connections_fail_closed():
    c,w,g,b=sample();g[-1]["connection_instance_id"]="second"
    try:evaluate(c,w,g,b,"safe",10,1)
    except ValueError as e: assert "one connection instance" in str(e)
    else:raise AssertionError("multiple gateway connections accepted")

def test_backend_receipt_mismatch_fails_closed():
    c,w,g,b=sample();b[-1]["tenant"]="tenant-z"
    try:evaluate(c,w,g,b,"safe",10,1)
    except ValueError as e: assert "disagree" in str(e) or "misrouted" in str(e)
    else:raise AssertionError("contradictory backend evidence accepted")
