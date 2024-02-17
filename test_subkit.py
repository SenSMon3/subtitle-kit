from pathlib import Path

import pytest
import subkit as s

ROOT = Path(__file__).parent / "examples"


def test_bilingual(tmp_path):
    doc = s.read(ROOT / "zh.srt")
    assert len(s.inspect(doc)) == 2
    s.clean(doc, True)
    s.shift(doc, -350)
    s.merge(doc, s.read(ROOT / "en.srt"), 350)
    assert (
        len(doc) == 3
        and doc[0].start == 850
        and doc[0].end == 2800
        and not s.inspect(doc)
    )
    for ext in ["ass", "srt", "vtt"]:
        p = tmp_path / ("one." + ext)
        s.write(doc, p)
        assert s.read(p)[0].plaintext == "天快黑了。\nIt's getting dark."
        with pytest.raises(FileExistsError):
            s.write(doc, p)


def test_gbk_and_shift(tmp_path):
    p = tmp_path / "gbk.srt"
    p.write_bytes((ROOT / "zh.srt").read_text("utf8").encode("gbk"))
    doc = s.read(p)
    s.shift(doc, -1300)
    assert doc[0].start == 0 and doc[0].text == "天快黑了。"
    with pytest.raises(ValueError):
        s.shift(doc, -9000)


def test_unmatched():
    a = s.read(ROOT / "zh.srt")
    s.clean(a, True)
    b = s.read(ROOT / "en.srt")
    s.shift(b, 12000)
    s.merge(a, b, 100)
    assert len(a) == 6


def test_nearest_is_not_always_the_best_first_match():
    # Using 1100 ms for the first cue would leave the second cue stranded.
    assert s.align([1000, 1300], [800, 1100], 250) == [(0, 0), (1, 1)]
    assert s.align([1000, 1300], [1290], 350) == [(1, 0)]
    assert s.align([], [90], 100) == []
    assert s.align([50, 50], [50], 0) == [(0, 0)]
