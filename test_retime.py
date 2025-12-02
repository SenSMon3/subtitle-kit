from fractions import Fraction
from pathlib import Path

import pytest

import retime as t
import subkit as s

EXAMPLE = Path(__file__).parent / "examples"


def test_timecode():
    assert t.milliseconds("01:02:03,4") == 3723400
    assert t.milliseconds("00:00:00.09") == 90
    assert t.milliseconds("73") == 73
    for value in ("-2", "1:60:00.0", "0:00:60,1", "1.1111"):
        with pytest.raises(ValueError):
            t.milliseconds(value)


def test_csv_error(tmp_path):
    path = tmp_path / "x.csv"
    path.write_text("source,target\n1,2\n\n2,something\n", encoding="utf-8-sig")
    with pytest.raises(ValueError, match="line 4"):
        t.anchors(path)


@pytest.mark.parametrize("pairs", [[], [(0, 1), (0, 3)], [(2, 3), (3, 3)],
                                   [(0, 4), (1, 3)], [(-1, 0)], [(True, 2)]])
def test_monotone(pairs):
    with pytest.raises(ValueError):
        t.Clock(pairs)


def test_shift():
    for extend in (False, True):
        clock = t.Clock([(400, 300)], extend)
        assert [clock(n) for n in (1, 400, 1000)] == [-99, 300, 900]


def test_segments():
    c = t.Clock([(100, 10), (200, 210), (300, 260)])
    assert [c(n) for n in (100, 150, 200, 250, 300)] == [10, 110, 210, 235, 260]
    assert c.segments[1].speed == Fraction(1, 2)


def test_edges():
    pairs = [(100, 150), (200, 350)]
    c, extended = t.Clock(pairs), t.Clock(pairs, True)
    assert (c(0), c(250)) == (50, 400)
    assert (extended(0), extended(250)) == (-50, 450)


def test_roundtrip():
    c = t.Clock([(0, 400), (2000, 2200), (3200, 4300)])
    rev = t.inverse(c)
    assert all(rev(c(x)) == x for x, _ in c.pairs)
    assert max(abs(rev(c(x)) - x) for x in range(3201)) <= 1


def test_zero():
    c = t.Clock([(1000, 0)])
    assert t.interval(c, 200, 1000) is None
    assert t.interval(c, 900, 1300) == (0, 300)
    with pytest.raises(ValueError):
        t.interval(c, 1, 1)


def test_short():
    c = t.Clock([(0, 0), (1000, 1)])
    assert t.interval(c, 700, 710) == (1, 2)


def test_copy():
    doc = s.read(EXAMPLE / "bilingual.srt")
    old = [(line.start, line.end, line.text) for line in doc]
    c = t.Clock([(0, 100), (1000, 1200), (3000, 4000)])
    output, dropped = t.transform(doc, c)
    assert not dropped
    assert [(e.start, e.end, e.text) for e in output] == [
        (c(a), c(b), text) for a, b, text in old]
    assert [(e.start, e.end, e.text) for e in doc] == old


def test_all_gone():
    doc = s.read(EXAMPLE / "bilingual.srt")
    with pytest.raises(ValueError, match="no subtitle left"):
        t.transform(doc, t.Clock([(99999, 0)]))


def test_file(tmp_path):
    src, mapping = EXAMPLE / "bilingual.srt", EXAMPLE / "anchors.csv"
    out = tmp_path / "mapped.srt"
    preview = t.run(src, mapping)
    assert not list(tmp_path.iterdir())
    assert t.run(src, mapping, out) == preview
    assert out.read_text("utf8") == (EXAMPLE / "mapped.srt").read_text("utf8")
    with pytest.raises(FileExistsError):
        t.run(src, mapping, out)
