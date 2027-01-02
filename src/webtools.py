"""webtools.py - small helpers for the ClipForge app."""
import hashlib
import re
from pathlib import Path


def safe_name(filename, data):
    """'My Talk (1).mp4' -> 'My_Talk_1_1a2b3c4d.mp4': safe for ffmpeg, new for new content."""
    path = Path(filename)
    stem = re.sub(r"[^A-Za-z0-9-]+", "_", path.stem).strip("_")[:40] or "video"
    return f"{stem}_{hashlib.md5(data).hexdigest()[:8]}{path.suffix.lower()}"


def find_output_folder(line):
    """Read the folder from the pipeline's FINISHED line, or return None."""
    if line.startswith("FINISHED:") and " ready in " in line:
        return Path(line.split(" ready in ", 1)[1].strip())
    return None