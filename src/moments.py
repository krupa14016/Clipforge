"""moments.py - pick the best moments from the scored chunks."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCORE_DIR = ROOT / "data" / "scores"
MOMENT_DIR = ROOT / "data" / "moments"


def pick_top(chunks, count=3):
    """Best `count` chunks. Ties are broken by hook score, then by earlier start time."""
    valid = [c for c in chunks if c.get("score") is not None]
    ranked = sorted(valid, key=lambda c: (-c["score"], -c["hook"], c["start"]))
    return ranked[:count]


def mmss(seconds):
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes}:{secs:02d}"


def newest_score_file():
    files = list(SCORE_DIR.glob("*.json"))
    if not files:
        raise SystemExit("No scores found. Run scorer.py first.")
    return max(files, key=lambda p: p.stat().st_mtime)


def find_moments(score_file, count=3):
    score_file = Path(score_file)
    data = json.loads(score_file.read_text(encoding="utf-8"))
    top = pick_top(data["chunks"], count)
    if not top:
        raise SystemExit("No valid scores to choose from.")
    moments = [{"rank": rank, **chunk} for rank, chunk in enumerate(top, start=1)]
    MOMENT_DIR.mkdir(parents=True, exist_ok=True)
    out_file = MOMENT_DIR / score_file.name
    payload = {"source": data["source"], "moments": moments}
    out_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_file, moments


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pick the best moments")
    parser.add_argument("scores", nargs="?", help="score file (default: newest)")
    parser.add_argument("--count", type=int, default=3, help="how many moments")
    args = parser.parse_args()
    source = Path(args.scores) if args.scores else newest_score_file()
    out_file, moments = find_moments(source, args.count)
    for m in moments:
        print(f"#{m['rank']}  chunk {m['id']}  {mmss(m['start'])} - {mmss(m['end'])}  score {m['score']}  {m['topic']}")
        print(f"     {m['reason']}")
    print("Saved:", out_file)


