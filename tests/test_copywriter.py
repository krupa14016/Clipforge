import pytest
from pydantic import ValidationError

import copywriter
from copywriter import PostCopy, check_numbers, credit_line

IDEA = "The rocket makes more thrust than any before."
HOOK = "This rocket pushes 8.8 million pounds of thrust"
CAPTION = "A look at the liftoff of the Artemis II rocket."


def make_copy(**changes):
    values = {"idea": IDEA, "hook": HOOK, "caption": CAPTION, "hashtags": ["space", "NASA", "rocket"]}
    values.update(changes)
    return PostCopy(**values)


def test_hashtags_are_cleaned_and_deduplicated():
    copy = make_copy(hashtags=["space", "#NASA", "Moon Landing", "SPACE"])
    assert copy.hashtags == ["#space", "#NASA", "#MoonLanding"]


def test_too_few_hashtags_are_rejected():
    with pytest.raises(ValidationError):
        make_copy(hashtags=["space", "NASA"])


def test_long_hook_is_rejected():
    with pytest.raises(ValidationError):
        make_copy(hook="one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen")


def test_invented_number_is_rejected():
    copy = make_copy(caption="The rocket first flew in 1969 and reached orbit.")
    with pytest.raises(ValueError):
        check_numbers(copy, "The rocket produces 8.8 million pounds of thrust.")


def test_numbers_from_the_passage_are_accepted():
    check_numbers(make_copy(), "The 6 million-pound rocket produces 8.8 million pounds of thrust.")


def test_retries_until_the_text_is_acceptable(monkeypatch):
    calls = []

    def fake_ask(passage, topic, temperature=0.0):
        calls.append(temperature)
        if len(calls) < 3:
            raise ValueError("bad answer")
        return make_copy()

    monkeypatch.setattr(copywriter, "ask_model", fake_ask)
    assert copywriter.write_copy("text", "topic", tries=3).hook == HOOK
    assert len(calls) == 3 and calls[2] > calls[0]


def test_gives_up_after_all_tries(monkeypatch):
    def always_bad(passage, topic, temperature=0.0):
        raise ValueError("bad answer")

    monkeypatch.setattr(copywriter, "ask_model", always_bad)
    with pytest.raises(RuntimeError):
        copywriter.write_copy("text", "topic", tries=2)


def test_credit_line_is_built_from_the_source_card():
    card = {"title": "Artemis II", "uploader": "NASA", "license": "not stated"}
    assert credit_line(card) == "Source: Artemis II (NASA). License: not stated."