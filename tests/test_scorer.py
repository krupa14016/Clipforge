import pytest
from pydantic import ValidationError

import scorer
from scorer import MomentScore

GOOD_REASON = "A clear and exciting launch moment."


def make_score():
    return MomentScore(topic="launch", reason=GOOD_REASON, hook=4, surprise=3, standalone=4)


def test_score_is_calculated_on_a_ten_point_scale():
    best = MomentScore(topic="launch", reason=GOOD_REASON, hook=5, surprise=5, standalone=5)
    assert best.score == 10.0


def test_short_reason_is_rejected():
    with pytest.raises(ValidationError):
        MomentScore(topic="launch", reason="7-8", hook=3, surprise=3, standalone=3)


def test_criterion_above_5_is_rejected():
    with pytest.raises(ValidationError):
        MomentScore(topic="launch", reason=GOOD_REASON, hook=6, surprise=3, standalone=3)


def test_retries_until_the_answer_is_valid(monkeypatch):
    calls = []

    def fake_ask(text, temperature=0.0):
        calls.append(temperature)
        if len(calls) < 3:
            raise ValueError("bad answer")
        return make_score()

    monkeypatch.setattr(scorer, "ask_model", fake_ask)
    result = scorer.score_chunk("some text", tries=3)
    assert result.score == 7.3
    assert len(calls) == 3
    assert calls[0] == 0.0 and calls[2] > calls[0]  # the temperature rose


def test_gives_up_after_all_tries(monkeypatch):
    def always_bad(text, temperature=0.0):
        raise ValueError("bad answer")

    monkeypatch.setattr(scorer, "ask_model", always_bad)
    with pytest.raises(RuntimeError):
        scorer.score_chunk("some text", tries=3)