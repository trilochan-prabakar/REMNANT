from quic_bound.qlog_adapter import parse_qlog_text

def test_qlog_json_sequence_extracts_nested_cid_and_path_frames():
    content='\x1e{"trace":{"common_fields":{"ODCID":"origin-1"}}}\n'
    content+='\x1e{"time":1.0,"name":"transport:packet_sent","data":{"frames":[{"frame_type":"new_connection_id","connection_id":"cid-2","sequence_number":1},{"frame_type":"path_challenge","data":"challenge-token"}]}}\n'
    content+='\x1e{"time":2.0,"name":"transport:packet_received","data":{"frames":[{"frame_type":"path_response","data":"challenge-token"},{"frame_type":"retire_connection_id","sequence_number":0}]}}\n'
    rows=parse_qlog_text(content)
    kinds=[x["type"] for x in rows]
    assert "qlog_new_connection_id" in kinds
    assert "qlog_path_challenge" in kinds
    assert "qlog_path_response" in kinds
    assert "qlog_retire_connection_id" in kinds
    assert all(x["original_connection_id"]=="origin-1" for x in rows)

