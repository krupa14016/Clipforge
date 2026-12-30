import pytest

from clipper import padded, with_retries


def test_padding_adds_a_little_on_both_sides():
    assert padded(10, 50, 1.0) == (9.0, 51.0)


def test_padding_never_goes_below_zero():
    assert padded(0.5, 40, 1.0)[0] == 0


def test_retries_until_success():
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise ValueError("network hiccup")
        return "ok"

    assert with_retries(flaky, tries=3, wait=0, errors=(ValueError,)) == "ok"
    assert len(calls) == 3


def test_gives_up_after_all_tries():
    def always_fails():
        raise ValueError("down")

    with pytest.raises(ValueError):
        with_retries(always_fails, tries=2, wait=0, errors=(ValueError,))
