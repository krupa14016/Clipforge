import csv
import json

import designer
import run_pipeline
import shorts

POST = {"rank": 1, "start": 77.0, "end": 118.0, "topic": "Rocket Launch",
        "hook": "This rocket shakes the sky", "caption": "A look at the liftoff.",
        "hashtags": ["#space", "#NASA", "#rocket"]}


def test_post_text_contains_hook_caption_tags_and_credit():
    text = run_pipeline.post_text(POST, "Source: NASA.")
    assert "HOOK: This rocket shakes the sky" in text
    assert "HASHTAGS: #space #NASA #rocket" in text
    assert "1:17 - 1:58" in text
    assert text.strip().endswith("Source: NASA.")


def test_post_text_without_a_hook_says_so():
    post = {**POST, "hook": None}
    assert "No text was written" in run_pipeline.post_text(post, None)


def test_package_copies_the_files_into_one_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(run_pipeline, "PACKAGE_DIR", tmp_path / "output")
    monkeypatch.setattr(shorts, "SHORTS_DIR", tmp_path / "shorts")
    monkeypatch.setattr(designer, "CARD_DIR", tmp_path / "cards")
    (tmp_path / "shorts").mkdir()
    (tmp_path / "cards").mkdir()
    (tmp_path / "shorts" / "abc_top1.mp4").write_bytes(b"video")
    (tmp_path / "cards" / "abc_top1.png").write_bytes(b"image")
    copy_file = tmp_path / "abc.json"
    copy_file.write_text(json.dumps({"credit": "Source: NASA.", "posts": [POST]}))
    folder = run_pipeline.package("abc", copy_file)
    assert (folder / "short_1.mp4").read_bytes() == b"video"
    assert (folder / "short_1.png").exists()
    assert (folder / "short_1.txt").exists()
    assert not (folder / "short_1.srt").exists()  # no subtitle file existed, so none is copied


def test_pipeline_run_is_logged(tmp_path, monkeypatch):
    monkeypatch.setattr(run_pipeline, "RUN_LOG", tmp_path / "runs.csv")
    run_pipeline.log_run("abc", {"analyse": 10.0, "clips": 20.0}, 3)
    rows = list(csv.DictReader((tmp_path / "runs.csv").open(encoding="utf-8")))
    assert rows[0]["total"] == "30.0" and rows[0]["shorts_made"] == "3"

def test_pipeline_calls_the_stages_in_order(tmp_path, monkeypatch):
    calls = []
    copy_file = tmp_path / "abc.json"
    copy_file.write_text(json.dumps({"credit": None, "posts": []}))
    p = run_pipeline
    monkeypatch.setattr(p, "PACKAGE_DIR", tmp_path / "output")
    monkeypatch.setattr(p, "RUN_LOG", tmp_path / "log.csv")
    monkeypatch.setattr(p.run_week1, "run", lambda *a: calls.append("analyse") or ("abc", []))
    monkeypatch.setattr(p.clipper, "make_clips", lambda *a: calls.append("clips") or ([], []))
    monkeypatch.setattr(p.shorts, "make_shorts", lambda *a: calls.append("shorts") or ([], []))
    monkeypatch.setattr(p.copywriter, "make_copy", lambda *a: calls.append("copy") or copy_file)
    monkeypatch.setattr(p.designer, "make_cards", lambda *a: calls.append("cards") or [])
    p.run_pipeline("some link")
    assert calls == ["analyse", "clips", "shorts", "copy", "cards"]