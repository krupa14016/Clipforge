from PIL import Image

from designer import HEIGHT, WIDTH, draw_card, short_credit, wrap_words


def test_wrap_words_keeps_lines_within_the_width():
    lines = wrap_words("aaaa bbbb cccc dddd", lambda s: len(s) * 10, 100)
    assert lines == ["aaaa bbbb", "cccc dddd"]


def test_a_single_long_word_gets_its_own_line():
    assert wrap_words("extraordinarily big", lambda s: len(s) * 10, 100) == ["extraordinarily", "big"]


def test_short_credit_uses_the_uploader_and_is_trimmed():
    assert short_credit({"uploader": "NASA"}) == "Source: NASA"
    assert len(short_credit({"uploader": "x" * 100})) == 48
    assert short_credit({}) == ""


def test_card_image_is_created_with_the_right_size(tmp_path):
    out = draw_card("This rocket pushes 8.8 million pounds of thrust", "Rocket Launch",
                    tmp_path / "card.png", credit="Source: NASA", handle="@clipforge")
    assert out.exists()
    assert Image.open(out).size == (WIDTH, HEIGHT)