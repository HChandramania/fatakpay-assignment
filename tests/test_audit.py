import copy
import json
from pathlib import Path

import pytest

from src.audit import validate_call
from scripts.inspect_dataset import audit


def row(**changes):
    return dict(speaker="Agent", text="Synthetic text", stime=0.0, etime=1.0, **{}) | changes


def test_valid_fixture():
    data = json.loads(Path("tests/fixtures/synthetic_call.json").read_text())
    assert validate_call(data) == {}


@pytest.mark.parametrize("value,code", [({}, "root_not_array"), ([], "empty_call"), ([None], "utterance_not_object"), ([{}], "missing_fields"), ([row(speaker="Other")], "invalid_speaker"), ([row(text=3)], "invalid_text"), ([row(text=" ")], "empty_text"), ([row(stime=True)], "invalid_timestamp"), ([row(etime=float('nan'))], "invalid_timestamp"), ([row(stime=-1)], "invalid_timestamp"), ([row(stime=2)], "end_before_start"), ([row(etime=0)], "zero_duration"), ([row(extra="private")], "extra_fields")])
def test_invalid(value, code):
    assert code in validate_call(value)


def test_order_overlap_and_preservation():
    data = [row(stime=2, etime=4), row(stime=1, etime=3)]
    original = copy.deepcopy(data)
    assert validate_call(data) == {"out_of_order": 1, "overlap": 1}
    assert data == original


def test_local_inventory_and_safe_aggregate(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    for name in ("a", "b"):
        (source / f"{name}.json").write_text(json.dumps([row(text="PRIVATE_SENTINEL")]))
    (source / "bad.json").write_text("{")
    result = audit(source, tmp_path / "private")
    assert result["files"] == 3
    assert result["counts"]["invalid_calls"] == 1
    assert result["normalized_duplicate_groups"] == 1
    assert result["group_count"] == 2
    assert "PRIVATE_SENTINEL" not in json.dumps(result)
    assert "PRIVATE_SENTINEL" not in (tmp_path / "private/inventory.json").read_text()
