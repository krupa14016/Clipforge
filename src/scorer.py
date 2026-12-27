"""scorer.py - ask a local LLM to score each chunk on three criteria."""
import argparse
import json
import time
from pathlib import Path

from ollama import chat
from pydantic import BaseModel, Field, computed_field

ROOT = Path(__file__).resolve().parent.parent
CHUNK_DIR = ROOT / "data" / "chunks"
SCORE_DIR = ROOT / "data" / "scores"
MODEL = "qwen2.5:3b"

SYSTEM_PROMPT = """You are an editor who picks the best moments for short videos (Reels, Shorts).
Judge the passage as a standalone 30-60 second short for a general audience.
Rate three criteria, each from 1 (very weak) to 5 (excellent):
- hook: would the first sentence make a stranger keep watching?
- surprise: does it contain a surprising fact, strong emotion or real excitement?
- standalone: can someone understand it without the rest of the video?
Write the reason first: one full sentence naming the strongest or weakest point.
Be strict. Most passages deserve 2 or 3. Give a 5 only rarely.
Answer only in the requested JSON format."""


class MomentScore(BaseModel):
    """The exact shape of the answer we accept from the model."""
    topic: str = Field(min_length=3)      # 2-5 words
    reason: str = Field(min_length=20)    # one full sentence, so "7-8" is rejected
    hook: int = Field(ge=1, le=5)
    surprise: int = Field(ge=1, le=5)
    standalone: int = Field(ge=1, le=5)

    @computed_field
    @property
    def score(self) -> float:
        """Total of the three criteria, shown on a 10-point scale."""
        return round((self.hook + self.surprise + self.standalone) / 15 * 10, 1)


def ask_model(text, temperature=0.0):
    """One call to the local model. Raises ValueError if the answer is invalid."""
    response = chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Passage:\n{text}"},
        ],
        format=MomentScore.model_json_schema(),
        options={"temperature": temperature, "seed": 42},
    )
    return MomentScore.model_validate_json(response.message.content)


def score_chunk(text, tries=3):
    """Ask up to `tries` times; each retry is a little more flexible."""
    for attempt in range(1, tries + 1):
        try:
            return ask_model(text, temperature=0.3 * (attempt - 1))
        except ValueError:  # pydantic's ValidationError is a kind of ValueError
            print(f"   attempt {attempt}/{tries}: invalid answer, retrying...")
    raise RuntimeError(f"No valid answer after {tries} tries")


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
        except RuntimeError as error:
            print(f"Chunk {chunk['id']}: {error}")
            result = {"topic": "", "reason": "model failed", "hook": None,
                      "surprise": None, "standalone": None, "score": None}
        results.append({**chunk, **result})
        print(f"Chunk {chunk['id']:>2} ({time.time() - started:4.1f}s)  score={result['score']}  "
              f"[hook {result['hook']}, surprise {result['surprise']}, standalone {result['standalone']}]  {result['topic']}")

    SCORE_DIR.mkdir(parents=True, exist_ok=True)
    out_file = SCORE_DIR / chunk_file.name
    payload = {"source": data["source"], "model": MODEL, "chunks": results}
    out_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_file


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Score transcript chunks with a local LLM")
    parser.add_argument("chunks", nargs="?", help="chunk file (default: newest)")
    parser.add_argument("--limit", type=int, help="only score the first N chunks")
    args = parser.parse_args()
    source = Path(args.chunks) if args.chunks else newest_chunk_file()
    try:
        print("Saved:", score_all(source, args.limit))
    except ConnectionError:
        raise SystemExit("Cannot reach Ollama. Open the Ollama app and try again.")