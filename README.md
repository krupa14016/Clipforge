# ClipForge

Turns a long video into ready-to-post shorts. Free and local, no paid APIs.

**Status:** Week 2 of 5 done.

![sample card](docs/sample_card.png)

## Run

    python src\run_pipeline.py "LINK-OR-FILE" --handle "Krupa"

## Stages

transcribe -> score moments -> cut clips -> 9:16 shorts with subtitles -> hook and caption -> quote card

## Tools

Python, yt-dlp, faster-whisper, Ollama (qwen2.5:3b), Pydantic, ffmpeg, Pillow, pytest

## Results (7.7 GB RAM, CPU only)

- NASA 5-minute test: transcribe 27 s, scoring 89 s
- AI top 3 matched 2 of my 3 picks
- Full pipeline on my own video: ___ s

## Limits

Small model, generic hooks, approximate subtitle timing, English only.