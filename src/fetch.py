"""fetch.py - get audio (or video) from a URL or a local file for ClipForge."""
import argparse
import shutil
import json
from pathlib import Path

import yt_dlp
from yt_dlp.utils import download_range_func

ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = ROOT / "data" / "input"


def is_url(text):
    return text.startswith(("http://", "https://"))

def save_card(card):
    """Remember where a video came from, so later steps can cut clips from the same source."""
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = INPUT_DIR / f"{card['id']}.info.json"
    path.write_text(json.dumps(card, indent=2, ensure_ascii=False), encoding="utf-8")

def check_license(info):
    """Show the license and ask before using a video that is not Creative Commons."""
    lic = info.get("license") or "not stated"
    print("Title    :", info.get("title"))
    print("Duration :", info.get("duration"), "seconds")
    print("License  :", lic)
    if "creative commons" not in lic.lower():
        answer = input("Not Creative Commons. Is it YOUR video or public domain? (yes/no): ")
        if answer.strip().lower() != "yes":
            raise SystemExit("Stopped. Use your own, Creative Commons or public-domain videos.")


def fetch(source, minutes=10, video=False):
    """Return the path of the file that the rest of ClipForge will use."""
    INPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Case 1: a file already on your laptop -> just copy it into data/input
    if not is_url(source):
        src = Path(source)
        if not src.exists():
            raise FileNotFoundError(f"File not found: {src}")
        target = INPUT_DIR / src.name
        shutil.copy(src, target)
        save_card({"id": target.stem, "title": src.name, "url": None, "path": str(target)})
        return target

    # Case 2: a link -> look at it first, without downloading anything
    with yt_dlp.YoutubeDL({"quiet": True, "noplaylist": True}) as ydl:
        info = ydl.extract_info(source, download=False)
    check_license(info)
    save_card({"id": info["id"], "title": info.get("title"), "uploader": info.get("uploader"),
               "license": info.get("license") or "not stated", "url": source})

    target = INPUT_DIR / f"{info['id']}.{'mp4' if video else 'mp3'}"
    if target.exists():
        print("Already downloaded:", target)
        return target

    options = {
        "outtmpl": str(INPUT_DIR / "%(id)s.%(ext)s"),
        "noplaylist": True,
    }
    if minutes:
        options["download_ranges"] = download_range_func(None, [(0, minutes * 60)])
        options["force_keyframes_at_cuts"] = True
    if video:
        options["format"] = "bv*[height<=720]+ba/b[height<=720]"
        options["merge_output_format"] = "mp4"
    else:
        options["format"] = "bestaudio/best"
        options["postprocessors"] = [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "128"}
        ]

    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([source])

    if not target.exists():
        raise RuntimeError("Download finished but the file was not found.")
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Get audio or video for ClipForge")
    parser.add_argument("source", help="a link (URL) or a file path")
    parser.add_argument("--minutes", type=int, default=10, help="only the first N minutes (0 = all)")
    parser.add_argument("--video", action="store_true", help="download video too (needed from Week 2)")
    args = parser.parse_args()
    path = fetch(args.source, minutes=args.minutes or None, video=args.video)
    print("Ready:", path)