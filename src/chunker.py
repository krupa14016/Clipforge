"""chunker.py - group transcript sentences into 30-60 second chunks."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRANSCRIPT_DIR = ROOT / "data" / "transcripts"
CHUNK_DIR = ROOT / "data" / "chunks"
SENTENCE_END = (".", "?", "!","|")


def newest_transcript():
    """Pick the most recently created transcript."""
    files = list(TRANSCRIPT_DIR.glob("*.json"))
    if not files:
        raise SystemExit("No transcript found. Run transcribe.py first.")
    return max(files, key=lambda p: p.stat().st_mtime)


def make_chunks(segments, min_sec=30, max_sec=60):
    """Return a list of chunks; each chunk is a list of transcript segments."""
    chunks = []
    current = []
    for seg in segments:
        current.append(seg)
        length = seg["end"] - current[0]["start"]
        ends_sentence = seg["text"].endswith(SENTENCE_END)
        if (length >= min_sec and ends_sentence) or length >= max_sec:
            chunks.append(current)
            current = []
    if current:  # sentences left over at the end
        leftover = current[-1]["end"] - current[0]["start"]
        if chunks and leftover < min_sec / 2:
            chunks[-1].extend(current)  # too short, so glue it to the previous chunk
        else:
            chunks.append(current)
    return chunks


def to_records(chunk_list):
    """Turn each chunk into a small dictionary that is easy to save as JSON."""
    records = []
    for number, group in enumerate(chunk_list, start=1):
        start, end = group[0]["start"], group[-1]["end"]
        records.append({
            "id": number,
            "start": start,
            "end": end,
            "duration": round(end - start, 2),
            "text": " ".join(s["text"] for s in group),
        })
    return records


def chunk_transcript(path, min_sec=30, max_sec=60):
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    records = to_records(make_chunks(data["segments"], min_sec, max_sec))
    CHUNK_DIR.mkdir(parents=True, exist_ok=True)
    out_file = CHUNK_DIR / path.name
    payload = {"source": data["source"], "chunks": records}
    out_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_file, records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Group a transcript into chunks")
    parser.add_argument("transcript", nargs="?", help="transcript file (default: newest)")
    parser.add_argument("--min", type=int, default=30, help="minimum seconds per chunk")
    parser.add_argument("--max", type=int, default=60, help="maximum seconds per chunk")
    args = parser.parse_args()
    source = Path(args.transcript) if args.transcript else newest_transcript()
    out_file, records = chunk_transcript(source, args.min, args.max)
    for c in records:
        print(f"Chunk {c['id']:>2}: {c['start']:7.2f} -> {c['end']:7.2f} ({c['duration']:5.1f}s)  {c['text'][:60]}...")
    print("Saved:", out_file)