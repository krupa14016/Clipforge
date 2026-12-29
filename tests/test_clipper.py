from clipper import padded


def test_padding_adds_a_little_on_both_sides():
    assert padded(10, 50, 1.0) == (9.0, 51.0)


def test_padding_never_goes_below_zero():
    assert padded(0.5, 40, 1.0)[0] == 0