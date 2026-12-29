"""clipper.py - make a short clip file for each top moment, straight from the link."""
import argparse
import json
import subprocess
from pathlib import Path

import yt_dlp
from yt_dlp.utils import download_range_func

from moments import mmss

ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = ROOT / "data" / "input"
MOMENT_DIR = ROOT / "data" / "moments"
CLIP_DIR = ROOT / "data" / "clips"
AUDIO_ONLY = {".mp3", ".wav", ".m4a"}


def padded(start, end, pad=1.0):
    """Add a little extra at both sides so words are not cut off."""
    return max(0, start - pad), end + pad


def clip_from_link(url, start, end, name):
    """Download ONLY the seconds start-end of the online video, not the whole video."""
    options = {
        "outtmpl": str(CLIP_DIR / f"{name}.%(ext)s"),
        "noplaylist": True,
        "format": "bv*[height<=720]+ba/b[height<=720]",
        "merge_output_format": "mp4",
        "download_ranges": download_range_func(None, [(start, end)]),
        "force_keyframes_at_cuts": True,   # cut exactly, not at the nearest keyframe
        "quiet": True,
        "no_warnings": True,
    }
    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])
    return CLIP_DIR / f"{name}.mp4"


def clip_from_file(path, start, end, name):
    """Cut a clip out of a video file on your laptop with ffmpeg."""
    if Path(path).suffix.lower() in AUDIO_ONLY:
        raise SystemExit("This source is audio only, so no video clips can be made.")
    out = CLIP_DIR / f"{name}.mp4"
    command = ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(start), "-i", str(path),
               "-t", str(round(end - start, 2)), "-c:v", "libx264", "-preset", "veryfast",
               "-crf", "23", "-c:a", "aac", str(out)]
    subprocess.run(command, check=True)
    return out


def newest_moments_file():
    files = list(MOMENT_DIR.glob("*.json"))
    if not files:
        raise SystemExit("No moments found. Run run_week1.py first.")
    return max(files, key=lambda p: p.stat().st_mtime)


def make_clips(moments_file, pad=1.0):
    moments_file = Path(moments_file)
    video = moments_file.stem
    card_file = INPUT_DIR / f"{video}.info.json"
    if not card_file.exists():
        raise SystemExit("No source card found. Run run_week1.py with the link or file again.")
    card = json.loads(card_file.read_text(encoding="utf-8"))
    moments = json.loads(moments_file.read_text(encoding="utf-8"))["moments"]

    CLIP_DIR.mkdir(parents=True, exist_ok=True)
    made = []
    for m in moments:
        start, end = padded(m["start"], m["end"], pad)
        name = f"{video}_top{m['rank']}"
        print(f"Clip #{m['rank']}: {mmss(start)} - {mmss(end)}  ({m['topic']})")
        print("   cutting (about 20-60 seconds)...")
        if card.get("url"):
            made.append(clip_from_link(card["url"], start, end, name))
        else:
            made.append(clip_from_file(card["path"], start, end, name))
        print("   saved:", made[-1].name)
    return made


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Make clip files for the top moments")
    parser.add_argument("moments", nargs="?", help="moments file (default: newest)")
    parser.add_argument("--pad", type=float, default=1.0, help="extra seconds at both ends")
    args = parser.parse_args()
    source = Path(args.moments) if args.moments else newest_moments_file()
    clips = make_clips(source, args.pad)
    print("Done:", len(clips), "clips in", CLIP_DIR)