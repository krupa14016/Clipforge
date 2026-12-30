"""shorts.py - turn each clip into a vertical 9:16 short with burned-in subtitles."""
import argparse
import json
import math
import subprocess
from pathlib import Path

from clipper import CLIP_DIR, newest_moments_file, padded
from moments import mmss

ROOT = Path(__file__).resolve().parent.parent
TRANSCRIPT_DIR = ROOT / "data" / "transcripts"
SHORTS_DIR = ROOT / "data" / "shorts"


def split_text(text, max_words=5):
    """Split a sentence into short, evenly sized pieces that fit on a phone screen."""
    words = text.split()
    parts = max(1, math.ceil(len(words) / max_words))
    base, extra = divmod(len(words), parts)
    pieces, i = [], 0
    for n in range(parts):
        size = base + (1 if n < extra else 0)
        pieces.append(" ".join(words[i:i + size]))
        i += size
    return pieces


def make_cues(segments, clip_start, clip_end, max_words=5):
    """Subtitle cues for one clip. Times are counted from the first second of the clip."""
    cues = []
    for seg in segments:
        start, end = max(seg["start"], clip_start), min(seg["end"], clip_end)
        length = seg["end"] - seg["start"]
        if not seg["text"].strip() or end <= start or (end - start) < 0.5 * length:
            continue  # empty, outside the clip, or mostly outside the clip
        pieces = split_text(seg["text"], max_words)
        total_chars = sum(len(p) for p in pieces)
        t = start
        for piece in pieces:
            piece_length = (end - start) * len(piece) / total_chars
            cues.append((round(t - clip_start, 2), round(t + piece_length - clip_start, 2), piece))
            t += piece_length
    return cues


def srt_time(seconds):
    ms = round(seconds * 1000)
    hours, ms = divmod(ms, 3_600_000)
    minutes, ms = divmod(ms, 60_000)
    secs, ms = divmod(ms, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def to_srt(cues):
    lines = []
    for number, (start, end, text) in enumerate(cues, start=1):
        lines += [str(number), f"{srt_time(start)} --> {srt_time(end)}", text, ""]
    return "\n".join(lines)


def vertical_filter(srt_name, font_size=12, width=720, height=1280):
    """ffmpeg recipe: blurred copy fills the 9:16 frame, the sharp video sits in the middle."""
    style = (f"FontName=Arial,FontSize={font_size},Bold=1,PrimaryColour=&H00FFFFFF,"
             "OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=60")
    return (
        "[0:v]split=2[bg][fg];"
        f"[bg]scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},boxblur=20:5[blur];"
        f"[fg]scale={width}:-2[front];"
        f"[blur][front]overlay=(W-w)/2:(H-h)/2,subtitles={srt_name}:force_style='{style}'[out]"
    )


def render_short(clip_file, srt_name, out_file, font_size=12):
    command = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(clip_file),
               "-filter_complex", vertical_filter(srt_name, font_size),
               "-map", "[out]", "-map", "0:a?",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out_file)]
    # run inside the shorts folder, so the subtitle file name needs no Windows path escaping
    subprocess.run(command, check=True, cwd=SHORTS_DIR)


def make_shorts(moments_file, pad=1.0, font_size=12, words=5, force=False):
    moments_file = Path(moments_file)
    video = moments_file.stem
    transcript_file = TRANSCRIPT_DIR / f"{video}.json"
    if not transcript_file.exists():
        raise SystemExit("Transcript not found. Run run_week1.py first.")
    segments = json.loads(transcript_file.read_text(encoding="utf-8"))["segments"]
    moments = json.loads(moments_file.read_text(encoding="utf-8"))["moments"]

    SHORTS_DIR.mkdir(parents=True, exist_ok=True)
    made, missing = [], []
    for m in moments:
        name = f"{video}_top{m['rank']}"
        clip_file = CLIP_DIR / f"{name}.mp4"
        out_file = SHORTS_DIR / f"{name}.mp4"
        print(f"Short #{m['rank']}  ({m['topic']})")
        if not clip_file.exists():
            print("   clip not found, run clipper.py first")
            missing.append(m["rank"])
            continue
        if out_file.exists() and not force:
            print("   already exists, skipping:", out_file.name)
            made.append(out_file)
            continue
        start, end = padded(m["start"], m["end"], pad)  # the same padding that clipper.py used
        cues = make_cues(segments, start, end, words)
        (SHORTS_DIR / f"{name}.srt").write_text(to_srt(cues), encoding="utf-8")
        print(f"   {len(cues)} subtitle lines, rendering (about 30-90 seconds)...")
        render_short(clip_file, f"{name}.srt", out_file, font_size)
        print("   saved:", out_file.name)
        made.append(out_file)
    return made, missing


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Make vertical shorts with subtitles")
    parser.add_argument("moments", nargs="?", help="moments file (default: newest)")
    parser.add_argument("--pad", type=float, default=1.0, help="must match the pad used by clipper.py")
    parser.add_argument("--font-size", type=int, default=12, help="subtitle size (try 9-16)")
    parser.add_argument("--words", type=int, default=5, help="most words per subtitle line")
    parser.add_argument("--force", action="store_true", help="remake shorts even if they exist")
    args = parser.parse_args()
    source = Path(args.moments) if args.moments else newest_moments_file()
    shorts, missing = make_shorts(source, args.pad, args.font_size, args.words, args.force)
    print("Done:", len(shorts), "shorts in", SHORTS_DIR)
    if missing:
        raise SystemExit(f"Missing clips for ranks {missing}. Run clipper.py first.")