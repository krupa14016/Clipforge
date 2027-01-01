"""run_week1.py - ONE command: a link or a file goes in, the best moments come out."""
import argparse
import csv
import json
import time
from pathlib import Path

import chunker
import fetch
import moments
import scorer
import transcribe

ROOT = Path(__file__).resolve().parent.parent
RUN_LOG = ROOT / "eval" / "runs.csv"
LABELS = ROOT / "eval" / "human_labels.json"
FIELDS = ["when", "video", "whisper", "fetch", "transcribe", "chunk", "score", "pick",
          "total", "top_chunks", "agreement"]


def timed(label, timings, func, *args, **kwargs):
    """Run one step and remember how many seconds it took."""
    started = time.time()
    result = func(*args, **kwargs)
    timings[label] = round(time.time() - started, 1)
    return result


def agreement(video, top):
    """How many of YOUR top chunks did the AI also choose? None if you have not labelled yet."""
    if not LABELS.exists():
        return None
    mine = json.loads(LABELS.read_text(encoding="utf-8")).get(video)
    if not mine:
        return None
    return len(set(mine) & {m["id"] for m in top})


def log_run(video, model, timings, top):
    """Add one row to eval/runs.csv. This file becomes your Week 5 evaluation data."""
    RUN_LOG.parent.mkdir(parents=True, exist_ok=True)
    new_file = not RUN_LOG.exists()
    step_times = {k: timings.get(k, "") for k in ("fetch", "transcribe", "chunk", "score", "pick")}
    row = {"when": time.strftime("%Y-%m-%d %H:%M"), "video": video, "whisper": model, **step_times,
           "total": round(sum(timings.values()), 1),
           "top_chunks": " ".join(str(m["id"]) for m in top),
           "agreement": agreement(video, top)}
    with RUN_LOG.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow(row)


def run(source, minutes=10, model="base", count=3, force=False):
    timings = {}
    audio = timed("fetch", timings, fetch.fetch, source, minutes=minutes or None)
    video = audio.stem

    transcript = transcribe.OUT_DIR / f"{video}.json"
    if force or not transcript.exists():
        transcript = timed("transcribe", timings, transcribe.transcribe, audio, model)
    else:
        print("Reusing transcript:", transcript.name)

    chunk_file, _ = timed("chunk", timings, chunker.chunk_transcript, transcript)

    scores = scorer.SCORE_DIR / f"{video}.json"
    if force or not scores.exists():
        scores = timed("score", timings, scorer.score_all, chunk_file)
    else:
        print("Reusing scores:", scores.name)

    _, top = timed("pick", timings, moments.find_moments, scores, count)

    print("\n" + "=" * 64)
    print(f"TOP {len(top)} MOMENTS for {video}")
    for m in top:
        opening = m["text"].split(". ")[0]
        print(f"#{m['rank']}  {moments.mmss(m['start'])} - {moments.mmss(m['end'])}  score {m['score']}  {m['topic']}")
        print(f"     opens with: {opening[:90]}")
    match = agreement(video, top)
    if match is not None:
        print(f"Agreement with your own picks: {match} of {len(top)}")
    print("-" * 64)
    print("Seconds per step:", timings)
    log_run(video, model, timings, top)
    return video, top


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ClipForge week 1: link or file in, best moments out")
    parser.add_argument("source", help="a link (URL) or a file path")
    parser.add_argument("--minutes", type=int, default=10, help="only the first N minutes (0 = all)")
    parser.add_argument("--model", default="base", help="whisper model: tiny, base or small")
    parser.add_argument("--count", type=int, default=3, help="how many moments to pick")
    parser.add_argument("--force", action="store_true", help="redo transcript and scores even if they exist")
    args = parser.parse_args()
    try:
        run(args.source, args.minutes, args.model, args.count, args.force)
    except ConnectionError:
        raise SystemExit("Cannot reach Ollama. Open the Ollama app and try again.")