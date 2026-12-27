import pytest
from pydantic import ValidationError

from scorer import MomentScore


def test_valid_score_is_accepted():
    assert MomentScore(topic="launch", reason="exciting", score=8).score == 8


def test_score_above_10_is_rejected():
    with pytest.raises(ValidationError):
        MomentScore(topic="launch", reason="exciting", score=11)