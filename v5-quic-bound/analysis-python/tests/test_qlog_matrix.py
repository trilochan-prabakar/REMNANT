import pytest
from quic_bound.matrix import expand_phase4_matrix
from quic_bound.qlog_adapter import parse_qlog

def test_phase_four_matrix_expands_to_72_unique_cases():
    rows=expand_phase4_matrix()
    assert len(rows)==72
    assert len({x["scenario_id"] for x in rows})==72
    assert {x["tenant_count"] for x in rows}=={2,3,5,10}

def test_qlog_adapter_extracts_explicit_cid_and_migration_events():
    document={"traces":[{"common_fields":{"ODCID":"abcd"},"events":[
      [1.0,"transport:connection_id_updated",{"old_connection_id":"aa","new_connection_id":"bb"}],
      [2.0,"connectivity:connection_migration",{"old_remote":"10.0.0.1:443","new_remote":"10.0.0.2:443"}],
      [3.0,"transport:packet_received",{"remote":"10.0.0.3:443"}]
    ]}]}
    rows=parse_qlog(document)
    assert [x["type"] for x in rows]==["qlog_cid_rotation_observed","qlog_path_migration_observed"]
    assert rows[0]["new_connection_id"]=="bb"
    assert rows[1]["old_path"]=="10.0.0.1:443"

def test_qlog_adapter_rejects_missing_trace_array():
    with pytest.raises(ValueError):
        parse_qlog({})
