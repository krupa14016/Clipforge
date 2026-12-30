from shorts import make_cues, split_text, srt_time, to_srt


def test_long_sentence_is_split_into_even_pieces():
    pieces = split_text("one two three four five six seven", 3)
    assert pieces == ["one two three", "four five", "six seven"]


def test_short_sentence_stays_in_one_piece():
    assert split_text("just four little words", 5) == ["just four little words"]


def test_srt_time_format():
    assert srt_time(3661.5) == "01:01:01,500"


def test_cues_start_at_zero_and_skip_outside_segments():
    segments = [
        {"start": 0, "end": 10, "text": "before the clip"},
        {"start": 10, "end": 20, "text": "one two three four"},
        {"start": 20, "end": 22, "text": "after the clip"},
    ]
    assert make_cues(segments, 10, 20) == [(0.0, 10.0, "one two three four")]


def test_segment_mostly_outside_the_clip_is_dropped():
    segments = [{"start": 18, "end": 30, "text": "mostly outside the clip"}]
    assert make_cues(segments, 10, 20) == []


def test_segment_mostly_inside_the_clip_is_kept_and_trimmed():
    segments = [{"start": 8, "end": 13, "text": "a b c"}]
    assert make_cues(segments, 10, 20) == [(0.0, 3.0, "a b c")]


def test_srt_text_has_numbers_and_arrows():
    text = to_srt([(0.0, 2.5, "hello there")])
    assert text.startswith("1\n00:00:00,000 --> 00:00:02,500\nhello there")