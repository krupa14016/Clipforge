from features import blend, heuristic_score


def test_numbers_and_power_words_raise_the_score():
    boring = "The crew checks the systems and then waits for the next step."
    exciting = "This was the first launch in 50 years, and it produced 8.8 million pounds of thrust."
    assert heuristic_score(exciting) > heuristic_score(boring)


def test_score_stays_between_0_and_10():
    text = "First! " + "1 2 3 4 5 6 7 8 9 million billion record? " * 5
    assert 0 <= heuristic_score(text) <= 10


def test_blend_mixes_both_scores():
    assert blend(4, 8) == 6.0
    assert blend(4, 8, llm_weight=1.0) == 4.0


def test_empty_text_does_not_crash():
    assert heuristic_score("") >= 0