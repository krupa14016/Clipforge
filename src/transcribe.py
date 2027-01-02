"""transcribe.py - turn an audio file into text with timestamps."""
import argparse
import json
import time
from pathlib import Path

from faster_whisper import WhisperModel

ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = ROOT / "data" / "input"
OUT_DIR = ROOT / "data" / "transcripts"
AUDIO_TYPES = {".mp3", ".mp4", ".wav", ".m4a", ".webm"}


def newest_audio():
    """Pick the most recently added file in data/input."""
    files = [p for p in INPUT_DIR.iterdir() if p.suffix.lower() in AUDIO_TYPES]
    if not files:
        raise SystemExit("No audio found in data/input. Run fetch.py first.")
    return max(files, key=lambda p: p.stat().st_mtime)


def transcribe(audio_path, model_size="base"):
    audio_path = Path(audio_path)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    started = time.time()

    # device="cpu": your laptop has no NVIDIA GPU
    # compute_type="int8": compact numbers, so it needs less memory
    model = WhisperModel(model_size, device="cpu", compute_type="int8")

    # vad_filter=True skips silence, which also avoids made-up words
    segments, info = model.transcribe(str(audio_path), language=None, vad_filter=True)
    print(f"Audio length: {info.duration:.0f} seconds")
    print(f"Language: {info.language} (sure: {info.language_probability:.0%})")

    results = []
    for seg in segments:  # Whisper produces the sentences one by one
        text = seg.text.strip()
        results.append({"start": round(seg.start, 2), "end": round(seg.end, 2), "text": text})
        print(f"[{seg.start:7.2f} -> {seg.end:7.2f}] {text}")

    data = {"source": audio_path.name, "model": model_size,
            "language": info.language, "segments": results}
    out_file = OUT_DIR / f"{audio_path.stem}.json"
    out_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Done in {time.time() - started:.0f} seconds")
    return out_file


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Transcribe audio with faster-whisper")
    parser.add_argument("audio", nargs="?", help="audio file (default: newest file in data/input)")
    parser.add_argument("--model", default="base", help="tiny, base or small")
    args = parser.parse_args()
    audio = Path(args.audio) if args.audio else newest_audio()
    print("Transcribing:", audio.name)
    print("Saved:", transcribe(audio, args.model))