"""features.py - simple, explainable signals that do not need an AI model."""
import re

POWER_WORDS = {"first", "never", "only", "record", "largest", "biggest", "fastest",
               "million", "billion", "history", "secret", "surprising", "incredible",
               "dangerous", "ever", "most"}


def heuristic_score(text):
    """Score 0-10 from four visible clues: numbers, power words, punchy opening, excitement."""
    words = re.findall(r"[a-z0-9'-]+", text.lower())
    first_sentence = re.split(r"(?<=[.!?])\s+", text.strip())[0]
    points = 0.0
    points += min(len(re.findall(r"\d[\d,.]*", text)), 5) * 0.8          # numbers: up to 4
    points += min(sum(w in POWER_WORDS for w in words), 3) * 1.0         # power words: up to 3
    first_len = len(first_sentence.split())
    points += 2 if first_len <= 14 else 1 if first_len <= 20 else 0      # short opening: up to 2
    points += 1 if ("?" in text or "!" in text) else 0                   # question or excitement: 1
    return round(min(points, 10), 1)


def blend(llm_score, heuristic, llm_weight=0.5):
    """Mix the AI's score with the rule-based score."""
    return round(llm_weight * llm_score + (1 - llm_weight) * heuristic, 1)