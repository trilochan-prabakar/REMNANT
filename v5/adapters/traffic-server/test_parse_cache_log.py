from pathlib import Path

import pytest

from parse_cache_log import FIELDS, parse_log, summarize


def test_parse_native_collapse_and_rww_fields(tmp_path: Path) -> None:
    path = tmp_path / "ats.log"
    path.write_text(
        "\\t".join(FIELDS)
        + "\\n"
        + "1730000000.125\\t12\\t4\\tGET\\t127.0.0.1\\tabc123\\t1\\tHIT_RWW\\t2\\t1\\t200\\t200\\n",
        encoding="utf-8",
    )

    rows = parse_log(path)
    assert len(rows) == 1
    assert rows[0]["cccs"] == 1
    assert rows[0]["chm"] == "HIT_RWW"
    assert rows[0]["crra"] == 2
    assert rows[0]["cwra"] == 1
    report = summarize(rows)
    assert report["cccs_counts"] == {"1": 1}
    assert report["chm_counts"] == {"HIT_RWW": 1}


def test_missing_numeric_field_is_null(tmp_path: Path) -> None:
    path = tmp_path / "ats.log"
    values = ["1730000000.125", "12", "4", "GET", "127.0.0.1", "abc123",
              "-", "-", "-", "-", "200", "200"]
    path.write_text("\\t".join(values) + "\\n", encoding="utf-8")
    assert parse_log(path)[0]["cccs"] is None


def test_rejects_wrong_column_count(tmp_path: Path) -> None:
    path = tmp_path / "ats.log"
    path.write_text("one\\ttwo\\n", encoding="utf-8")
    with pytest.raises(ValueError, match="expected 12 fields"):
        parse_log(path)


def test_rejects_invalid_integer(tmp_path: Path) -> None:
    path = tmp_path / "ats.log"
    values = ["1730000000.125", "12", "4", "GET", "127.0.0.1", "abc123",
              "not-an-int", "HIT_RWW", "2", "1", "200", "200"]
    path.write_text("\\t".join(values) + "\\n", encoding="utf-8")
    with pytest.raises(ValueError, match="cccs is not an integer"):
        parse_log(path)
