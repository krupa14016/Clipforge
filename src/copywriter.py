"""copywriter.py - write a hook, caption and hashtags for each short, as validated JSON."""
import argparse
import json
import re
from pathlib import Path

from ollama import chat
from pydantic import BaseModel, Field, field_validator

from clipper import newest_moments_file
from scorer import MODEL

ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = ROOT / "data" / "input"
COPY_DIR = ROOT / "data" / "copy"

SYSTEM_PROMPT = """You write text for short vertical videos (Reels, Shorts).
You get the spoken words of one clip. Fill in these fields in this order:
- idea: the single most interesting fact in the passage, in one sentence.
- hook: ONE opening line of at most 12 words that makes a stranger curious. Use a surprising fact, a question or a bold claim from the passage.
- caption: one or two friendly sentences, at most 200 characters, saying what the clip shows.
- hashtags: 3 to 5 relevant hashtags, one word each.
Rules: use only facts and numbers that appear in the passage. Never invent numbers. No emojis.
Answer only in the requested JSON format."""


class PostCopy(BaseModel):
    """The exact shape of the text we accept from the model."""
    idea: str = Field(min_length=15)
    hook: str = Field(min_length=10, max_length=100)
    caption: str = Field(min_length=20, max_length=250)
    hashtags: list[str] = Field(min_length=3, max_length=6)

    @field_validator("hook")
    @classmethod
    def hook_is_short(cls, hook):
        if len(hook.split()) > 14:
            raise ValueError("hook has more than 14 words")
        return hook

    @field_validator("hashtags", mode="before")
    @classmethod
    def clean_tags(cls, tags):
        """Fix small mistakes instead of rejecting: add '#', drop spaces, remove duplicates."""
        cleaned = []
        for tag in tags:
            tag = "#" + "".join(ch for ch in str(tag) if ch.isalnum())
            if len(tag) > 1 and tag.lower() not in [t.lower() for t in cleaned]:
                cleaned.append(tag)
        return cleaned[:6]


NUMBER = r"\d+(?:[.,]\d+)*"


def check_numbers(copy, passage):
    """Reject text that contains a number which is not in the passage (an invented fact)."""
    allowed = set(re.findall(NUMBER, passage))
    used = set(re.findall(NUMBER, f"{copy.hook} {copy.caption}"))
    invented = used - allowed
    if invented:
        raise ValueError(f"invented numbers: {sorted(invented)}")


def ask_model(passage, topic, temperature=0.0):
    """One call to the local model. Raises ValueError if the answer is not acceptable."""
    response = chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Topic: {topic}\nPassage:\n{passage}"},
        ],
        format=PostCopy.model_json_schema(),
        options={"temperature": temperature, "seed": 42},
    )
    copy = PostCopy.model_validate_json(response.message.content)
    check_numbers(copy, passage)
    return copy


def write_copy(passage, topic, tries=3):
    """Ask up to `tries` times; each retry is a little more flexible."""
    for attempt in range(1, tries + 1):
        try:
            return ask_model(passage, topic, temperature=0.3 * (attempt - 1))
        except ValueError as error:  # pydantic's ValidationError is a kind of ValueError
            reason = str(error).strip().splitlines()[0][:70]
            print(f"   attempt {attempt}/{tries} rejected: {reason}")
    raise RuntimeError(f"No acceptable text after {tries} tries")


def credit_line(card):
    """Credit text built by code, not by the AI, so it is always correct."""
    title = card.get("title") or "unknown title"
    who = card.get("uploader") or "unknown uploader"
    licence = card.get("license") or "not stated"
    return f"Source: {title} ({who}). License: {licence}."


def make_copy(moments_file):
    moments_file = Path(moments_file)
    video = moments_file.stem
    moments = json.loads(moments_file.read_text(encoding="utf-8"))["moments"]
    card_file = INPUT_DIR / f"{video}.info.json"
    card = json.loads(card_file.read_text(encoding="utf-8")) if card_file.exists() else {}

    posts = []
    for m in moments:
        print(f"Short #{m['rank']}  ({m['topic']})")
        try:
            result = write_copy(m["text"], m["topic"]).model_dump()
        except RuntimeError as error:
            print("  ", error)
            result = {"idea": "", "hook": None, "caption": None, "hashtags": []}
        posts.append({"rank": m["rank"], "start": m["start"], "end": m["end"],
                      "topic": m["topic"], **result})
        if result["hook"]:
            print("   hook   :", result["hook"])
            print("   caption:", result["caption"])
            print("   tags   :", " ".join(result["hashtags"]))

    COPY_DIR.mkdir(parents=True, exist_ok=True)
    out_file = COPY_DIR / f"{video}.json"
    payload = {"source": video, "credit": credit_line(card) if card else None, "posts": posts}
    out_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_file


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Write hook, caption and hashtags for each short")
    parser.add_argument("moments", nargs="?", help="moments file (default: newest)")
    args = parser.parse_args()
    source = Path(args.moments) if args.moments else newest_moments_file()
    try:
        print("Saved:", make_copy(source))
    except ConnectionError:
        raise SystemExit("Cannot reach Ollama. Open the Ollama app and try again.")