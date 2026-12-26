from parse_vsl import parse_vsl


def test_correlates_request_to_backend_without_claiming_attachment():
    sample = """*   << Request  >> 100
-   Begin          req 1 rxreq
-   ReqURL         /v1/response?experiment_id=trial-1
-   VCL_return     miss
-   Link           bereq 101 fetch
-   RespStatus     200
**  << BeReq    >> 101
--  Begin          bereq 100 fetch
--  BereqURL       /v1/response?experiment_id=trial-1
--  BerespStatus   200
"""
    result = parse_vsl(sample)
    row = result["experiments"]["trial-1"]
    assert row["request_transactions"] == 1
    assert row["linked_backend_transactions"] == 1
    assert row["response_statuses"] == ["200"]
    assert result["attachment_evidence_grade"] == "C"
    assert result["attachment_claim"] is False


def test_ignores_requests_without_experiment_id():
    sample = """*   << Request  >> 100
-   ReqURL         /healthz
-   RespStatus     200
"""
    result = parse_vsl(sample)
    assert result["experiments"]["unidentified"]["request_transactions"] == 1
