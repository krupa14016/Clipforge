from moments import pick_top


def chunk(number, score, hook=3, start=0):
    return {"id": number, "score": score, "hook": hook, "start": start}


def test_highest_scores_come_first():
    top = pick_top([chunk(1, 4), chunk(2, 9), chunk(3, 7)], 2)
    assert [c["id"] for c in top] == [2, 3]


def test_ties_are_broken_by_hook_then_start():
    chunks = [chunk(1, 6, hook=2, start=0), chunk(2, 6, hook=4, start=50), chunk(3, 6, hook=4, start=10)]
    assert [c["id"] for c in pick_top(chunks, 3)] == [3, 2, 1]


def test_failed_chunks_are_skipped():
    assert [c["id"] for c in pick_top([chunk(1, None), chunk(2, 5)], 3)] == [2]