from chunker import make_chunks


def seg(start, end, text):
    return {"start": start, "end": end, "text": text}


def test_chunk_closes_at_sentence_end_after_minimum():
    segs = [seg(0, 20, "First part"), seg(20, 35, "ends here."), seg(35, 70, "Next one.")]
    chunks = make_chunks(segs, 30, 60)
    assert len(chunks) == 2
    assert len(chunks[0]) == 2


def test_chunk_is_closed_at_maximum_without_punctuation():
    segs = [seg(0, 20, "a"), seg(20, 40, "b"), seg(40, 60, "c"), seg(60, 80, "d")]
    chunks = make_chunks(segs, 30, 60)
    assert chunks[0][-1]["end"] == 60


def test_tiny_leftover_is_glued_to_previous_chunk():
    segs = [seg(0, 35, "Done."), seg(35, 45, "tail")]
    chunks = make_chunks(segs, 30, 60)
    assert len(chunks) == 1
    assert len(chunks[0]) == 2