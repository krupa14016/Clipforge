"""run_pipeline.py - ONE command: a link or file goes in, a folder of finished shorts comes out."""
import argparse
import csv
import json
import shutil
import time
from pathlib import Path

import clipper
import copywriter
import designer
import moments
import run_week1
import shorts
from moments import mmss

ROOT = Path(__file__).resolve().parent.parent
PACKAGE_DIR = ROOT / "data" / "output"
RUN_LOG = ROOT / "eval" / "pipeline_runs.csv"
FIELDS = ["when", "video", "analyse", "clips", "shorts", "copy", "cards", "total", "shorts_made"]


def timed(label, timings, func, *args, **kwargs):
    """Run one stage and remember how many seconds it took."""
    started = time.time()
    result = func(*args, **kwargs)
    timings[label] = round(time.time() - started, 1)
    return result


def post_text(post, credit):
    """The text file that goes next to each short: hook, caption, hashtags, credit."""
    lines = [f"Moment in the source video: {mmss(post['start'])} - {mmss(post['end'])}",
             f"Topic: {post['topic']}", ""]
    if post.get("hook"):
        lines += [f"HOOK: {post['hook']}", f"CAPTION: {post['caption']}",
                  "HASHTAGS: " + " ".join(post["hashtags"]), ""]
    else:
        lines += ["No text was written for this short.", ""]
    if credit:
        lines.append(credit)
    return "\n".join(lines) + "\n"


def package(video, copy_file):
    """Gather the video, card, subtitles and text of every short into one tidy folder."""
    data = json.loads(Path(copy_file).read_text(encoding="utf-8"))
    folder = PACKAGE_DIR / video
    folder.mkdir(parents=True, exist_ok=True)
    for post in data["posts"]:
        n = post["rank"]
        parts = {"mp4": shorts.SHORTS_DIR / f"{video}_top{n}.mp4",
                 "srt": shorts.SHORTS_DIR / f"{video}_top{n}.srt",
                 "png": designer.CARD_DIR / f"{video}_top{n}.png"}
        for extension, source in parts.items():
            if source.exists():
                shutil.copy2(source, folder / f"short_{n}.{extension}")
        (folder / f"short_{n}.txt").write_text(post_text(post, data.get("credit")), encoding="utf-8")
    return folder


def log_run(video, timings, shorts_made):
    """Add one row to eval/pipeline_runs.csv (more evidence for your Week 5 evaluation)."""
    RUN_LOG.parent.mkdir(parents=True, exist_ok=True)
    new_file = not RUN_LOG.exists()
    row = {"when": time.strftime("%Y-%m-%d %H:%M"), "video": video,
           **{k: timings.get(k, "") for k in ("analyse", "clips", "shorts", "copy", "cards")},
           "total": round(sum(timings.values()), 1), "shorts_made": shorts_made}
    with RUN_LOG.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow(row)


def run_pipeline(source, minutes=10, model="base", count=3, handle="", force=False):
    timings = {}
    video, _ = timed("analyse", timings, run_week1.run, source, minutes, model, count, force)
    moments_file = moments.MOMENT_DIR / f"{video}.json"

    print("\n--- Step 2: cutting clips ---")
    _, failed_clips = timed("clips", timings, clipper.make_clips, moments_file, 1.0, force)
    print("\n--- Step 3: vertical shorts with subtitles ---")
    made_shorts, _ = timed("shorts", timings, shorts.make_shorts, moments_file, 1.0, 12, 5, force)
    print("\n--- Step 4: hook, caption and hashtags ---")
    copy_file = timed("copy", timings, copywriter.make_copy, moments_file)
    print("\n--- Step 5: quote cards ---")
    timed("cards", timings, designer.make_cards, copy_file, handle, force)

    folder = package(video, copy_file)
    log_run(video, timings, len(made_shorts))
    print("\n" + "=" * 64)
    print(f"FINISHED: {len(made_shorts)} shorts ready in {folder}")
    if failed_clips:
        print("Clips that failed (run the same command again):", failed_clips)
    print("Seconds per stage:", timings)
    return folder


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ClipForge: link or file in, finished shorts out")
    parser.add_argument("source", help="a link (URL) or a file path")
    parser.add_argument("--minutes", type=int, default=10, help="only the first N minutes (0 = all)")
    parser.add_argument("--model", default="base", help="whisper model: tiny, base or small")
    parser.add_argument("--count", type=int, default=3, help="how many shorts to make")
    parser.add_argument("--handle", default="", help="your account name, shown on the cards")
    parser.add_argument("--force", action="store_true", help="redo everything, even finished work")
    args = parser.parse_args()
    try:
        run_pipeline(args.source, args.minutes, args.model, args.count, args.handle, args.force)
    except ConnectionError:
        raise SystemExit("Cannot reach Ollama. Open the Ollama app and try again.")