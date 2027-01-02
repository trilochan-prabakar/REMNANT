from quic_bound.qlog_adapter import parse_qlog_text

def test_qlog_json_sequence_records_are_parsed():
    content='\\x1e{"qlog_format":"JSON-SEQ"}\\n\\x1e[1.0,"transport:connection_id_updated",{"old_connection_id":"a","new_connection_id":"b"}]\\n'
    rows=parse_qlog_text(content)
    assert len(rows)==1
    assert rows[0]["type"]=="qlog_cid_rotation_observed"
