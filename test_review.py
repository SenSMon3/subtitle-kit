import itertools
import json
from collections import Counter
from pathlib import Path

import pytest

import review as r
import subkit as s

EXAMPLE = Path(__file__).parent / "examples"


def test_visible():
    assert r.visible("a\u0301  中文\n") == r.visible("á中文") == 3
    assert r.visible("\u200b \t") == 0


def test_style():
    event = s.subs.SSAEvent(start=0, end=500, text=r"{\i1}好\N啊")
    assert r.cps(event) == 4
    event.end = 0
    assert r.cps(event) is None
