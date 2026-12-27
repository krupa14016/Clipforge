"""scorer.py - ask a local LLM to score each chunk on three criteria."""
import argparse
import json
import time
from pathlib import Path

from ollama import chat
from pydantic import BaseModel, Field, computed_field
from features import blend, heuristic_score

ROOT = Path(__file__).resolve().parent.parent
CHUNK_DIR = ROOT / "data" / "chunks"
SCORE_DIR = ROOT / "data" / "scores"
MODEL = "qwen2.5:3b"

SYSTEM_PROMPT = """You are an editor who picks the best moments for short videos (Reels, Shorts).
Judge the passage as a standalone 30-60 second short for a general audience.
Rate three criteria, each from 1 to 5:
- hook: would the first sentence make a stranger keep watching?
- surprise: does it contain a surprising fact, strong emotion or real excitement?
- standalone: can someone understand it without the rest of the video?
Scale: 1 = very weak, 3 = average for a documentary, 5 = could go viral.
Different passages are different, so use the full range and do not give every passage the same three numbers.
Write the reason first: one full sentence about this passage only.
The topic must be 2 to 5 words, never a copy of the passage.
Answer only in the requested JSON format."""


class MomentScore(BaseModel):
    """The exact shape of the answer we accept from the model."""
    topic: str = Field(min_length=3, max_length=40)   # 2-5 words, never the whole passage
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
        llm = result["score"]
        rules = heuristic_score(chunk["text"])
        final = None if llm is None else blend(llm, rules)
        results.append({**chunk, **result, "llm_score": llm, "heuristic": rules, "score": final})
        print(f"Chunk {chunk['id']:>2} ({time.time() - started:4.1f}s)  final={final}  "
              f"[AI {llm}, rules {rules}]  {result['topic']}")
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