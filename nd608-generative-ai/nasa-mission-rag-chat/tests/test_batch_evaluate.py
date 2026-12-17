import pytest

import batch_evaluate
from conftest import ROOT

CATEGORIES = {"overview", "emergency", "disaster analysis", "crew", "technical", "timeline"}


def test_dataset_loads_and_covers_categories():
    items = batch_evaluate.load_dataset(str(ROOT / "evaluation_dataset.txt"))
    assert len(items) >= 5
    assert {i["CATEGORY"] for i in items} == CATEGORIES
    assert {i["MISSION"] for i in items} == {"apollo_11", "apollo_13", "challenger"}
    assert len({i["ID"] for i in items}) == len(items)
    assert all(i["QUESTION"].endswith("?") and len(i["EXPECTED"]) > 20 for i in items)


def test_malformed_dataset_rejected(tmp_path):
    bad = tmp_path / "bad.txt"
    bad.write_text("ID: x\nCATEGORY: crew\nQUESTION: Who?\n", encoding="utf-8")
    with pytest.raises(ValueError, match="EXPECTED"):
        batch_evaluate.load_dataset(str(bad))
    bad.write_text("just some text\n", encoding="utf-8")
    with pytest.raises(ValueError, match="malformed"):
        batch_evaluate.load_dataset(str(bad))


def test_aggregate_mean_min_max():
    results = [{"scores": {"faithfulness": 1.0, "bleu": 0.2}},
               {"scores": {"faithfulness": 0.5, "warning": "x"}},
               {"scores": {"error": "bad"}}]
    agg = batch_evaluate.aggregate(results)
    assert agg["faithfulness"] == {"mean": 0.75, "min": 0.5, "max": 1.0, "n": 2}
    assert agg["bleu"]["n"] == 1
