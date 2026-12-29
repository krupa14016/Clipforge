# Clipforge
# ClipForge

An AI creator team that turns a long video into ready-to-post shorts.
100% free and local: no paid APIs. Built step by step as a learning project.

**Status:** Week 1 of 5 done. A link or file goes in, the best 3 moments come out.

## How it works (Week 1)

    link or file -> audio -> transcript -> 30-60 s chunks -> AI + rule scores -> top 3 moments

| Step | File | What it does | Tool |
|---|---|---|---|
| fetch | src/fetch.py | gets audio only, first N minutes, shows the license | yt-dlp |
| transcribe | src/transcribe.py | speech to text with timestamps | faster-whisper (base, int8, CPU) |
| chunk | src/chunker.py | groups sentences into 30-60 s chunks at sentence ends | Python |
| score | src/scorer.py | local LLM rates hook, surprise, standalone as validated JSON, with retries | Ollama qwen2.5:3b, Pydantic |
| rules | src/features.py | numbers, power words, short opening; blended with the AI score | Python |
| pick | src/moments.py | top 3 chunks, ties broken by hook then time | Python |
| run all | src/run_week1.py | one command, logs timings to eval/runs.csv | Python |

## Run it

    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    python src\run_week1.py "VIDEO-LINK" --minutes 5
    pytest

Needs ffmpeg and Ollama (`ollama pull qwen2.5:3b`).

## Results on my laptop (7.7 GB RAM, CPU only)

| Test video | Length used | Transcribe | Score | Total | AI picks that match mine |
|---|---|---|---|---|---|
| NASA Artemis II animation | 5 min | 31 s | ___ s | ___ s | ___ of 3 |

## Design decisions

- Audio only and the first N minutes, because a CPU laptop needs small inputs.
- A 3B model gave near-identical scores, so I blend its score with simple explainable rules.
- Every model answer is validated with Pydantic and retried with a slightly higher temperature.
- `av` is pinned below 19 because PyAV 19 broke faster-whisper.

## Limits

- Small local models make mistakes with technical words and are inconsistent judges.
- The rules are simple clues, not understanding. English only. Tested on few videos so far.

## Content rule

Use only your own, Creative Commons or public-domain videos.

## Roadmap

Week 2 clips, captions, quote cards. Week 3 RAG and a Critic loop. Week 4 MCP and Telegram approval. Week 5 n8n automation, dashboard, evaluation.