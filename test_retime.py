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
