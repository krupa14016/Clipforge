from webtools import find_output_folder, safe_name


def test_safe_name_removes_risky_characters():
    name = safe_name("My Talk (1), it's.MP4", b"abc")
    assert name.startswith("My_Talk_1_it_s_") and name.endswith(".mp4")


def test_different_content_gets_a_different_name():
    assert safe_name("a.mp4", b"one") != safe_name("a.mp4", b"two")


def test_output_folder_is_read_from_the_finished_line():
    line = "FINISHED: 3 shorts ready in D:\\clipforge\\data\\output\\abc\n"
    assert str(find_output_folder(line)).endswith("abc")
    assert find_output_folder("Short #1") is None