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
