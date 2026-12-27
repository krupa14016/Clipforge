"""scorer.py - ask a local LLM to score each chunk from 1 to 10."""
import argparse
import json
import time
from pathlib import Path

from ollama import chat
from pydantic import BaseModel, Field, ValidationError

ROOT = Path(__file__).resolve().parent.parent
CHUNK_DIR = ROOT / "data" / "chunks"
SCORE_DIR = ROOT / "data" / "scores"
MODEL = "qwen2.5:3b"

SYSTEM_PROMPT = """You are an editor who picks the best moments for short videos (Reels, Shorts).
Rate how interesting the passage would be as a standalone 30-60 second short, for a general audience.
Scoring guide:
1-3 = dull, needs outside context, or just a list of facts
4-6 = fine, but nothing special
7-8 = interesting: a clear idea or a surprising fact
9-10 = excellent: surprising, emotional or exciting, with a strong opening line
Be strict. Use the whole scale and do not give every passage the same score.
Answer only in the requested JSON format."""


class MomentScore(BaseModel):
    """The exact shape of the answer we accept from the model."""
    topic: str                        # 2-5 words, what the passage is about
    reason: str                       # one short sentence
    score: int = Field(ge=1, le=10)   # must be a whole number from 1 to 10


def score_chunk(text):
    response = chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Passage:\n{text}"},
        ],
        format=MomentScore.model_json_schema(),  # tell Ollama the JSON shape we want
        options={"temperature": 0},              # 0 = same input gives same answer
    )
    return MomentScore.model_validate_json(response.message.content)  # check the answer


def newest_chunk_file():
    files = list(CHUNK_DIR.glob("*.json"))
    if not files:
        raise SystemExit("No chunks found. Run chunker.py first.")
    return max(files, key=lambda p: p.stat().st_mtime)


def score_all(chunk_file, limit=None):
    chunk_file = Path(chunk_file)
    data = json.loads(chunk_file.read_text(encoding="utf-8"))
    chunks = data["chunks"][:limit] if limit else data["chunks"]

    results = []
    for chunk in chunks:
        started = time.time()
        try:
            result = score_chunk(chunk["text"]).model_dump()
        except ValidationError as error:
            print(f"Chunk {chunk['id']}: invalid answer from the model ({error.error_count()} problems)")
            result = {"topic": "", "reason": "invalid model answer", "score": None}
        results.append({**chunk, **result})  # chunk info + the AI's answer in one record
        print(f"Chunk {chunk['id']:>2} ({time.time() - started:4.1f}s)  score={result['score']}  {result['topic']}")

    SCORE_DIR.mkdir(parents=True, exist_ok=True)
    out_file = SCORE_DIR / chunk_file.name
    payload = {"source": data["source"], "model": MODEL, "chunks": results}
    out_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_file


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Score transcript chunks with a local LLM")
    parser.add_argument("chunks", nargs="?", help="chunk file (default: newest)")
    parser.add_argument("--limit", type=int, help="only score the first N chunks (good for testing)")
    args = parser.parse_args()
    source = Path(args.chunks) if args.chunks else newest_chunk_file()
    try:
        print("Saved:", score_all(source, args.limit))
    except ConnectionError:
        raise SystemExit("Cannot reach Ollama. Open the Ollama app and try again.")