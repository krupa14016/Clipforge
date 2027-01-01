import csv
import json

import run_week1


def test_agreement_counts_matching_chunks(tmp_path, monkeypatch):
    labels = tmp_path / "labels.json"
    labels.write_text(json.dumps({"abc": [1, 3, 6]}))
    monkeypatch.setattr(run_week1, "LABELS", labels)
    top = [{"id": 3}, {"id": 1}, {"id": 4}]
    assert run_week1.agreement("abc", top) == 2
    assert run_week1.agreement("other", top) is None


def test_agreement_is_none_without_labels_file(tmp_path, monkeypatch):
    monkeypatch.setattr(run_week1, "LABELS", tmp_path / "missing.json")
    assert run_week1.agreement("abc", [{"id": 1}]) is None


def test_run_is_logged_to_csv(tmp_path, monkeypatch):
    monkeypatch.setattr(run_week1, "RUN_LOG", tmp_path / "runs.csv")
    monkeypatch.setattr(run_week1, "LABELS", tmp_path / "missing.json")
    run_week1.log_run("abc", "base", {"fetch": 1.0, "transcribe": 30.0}, [{"id": 3}, {"id": 1}])
    rows = list(csv.DictReader((tmp_path / "runs.csv").open(encoding="utf-8")))
    assert rows[0]["video"] == "abc"
    assert rows[0]["total"] == "31.0"
    assert rows[0]["top_chunks"] == "3 1"

