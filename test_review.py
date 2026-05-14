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


def test_source_lines():
    doc = s.read(EXAMPLE / "bilingual.srt")
    doc.events.reverse()
    doc[1].type = "Comment"
    assert [i for i, _ in r.dialogue(doc)] == [3, 1]


def test_join():
    assert r.union([(6, 9), (0, 5), (5, 6), (2, 4), (20, 13)]) == [(0, 9)]
    assert r.union([]) == []


def test_scan():
    intervals = list(itertools.combinations(range(6), 2))
    for spans in itertools.combinations_with_replacement(intervals, 3):
        expected = Counter(sum(a <= n < b for a, b in spans) for n in range(6))
        expected.pop(0, None)
        assert r.depth(spans) == expected
        assert sum(expected.values()) == sum(b - a for a, b in r.union(spans))


def test_gap():
    spans = [(4, 8), (10, 13), (14, 18)]
    assert r.pauses(spans, 2) == [{"start": 8, "end": 10, "ms": 2}]
    with pytest.raises(ValueError):
        r.pauses(spans, -1)


def test_quantile():
    assert r.percentile([2, 7, 5], 0.95) == 7
    assert r.percentile([2, 7, 5], 0.5) == 5
    assert r.percentile([], 1) is None
    with pytest.raises(ValueError):
        r.percentile([2], 0)


def test_fast():
    a = s.subs.SSAEvent(start=0, end=100, text="ab")
    assert r.fast([(1, a)], 20) == []
    assert [v["line"] for v in r.fast([(2, a), (1, a)], 19)] == [1, 2]


def test_triple():
    data = r.analyze([s.subs.SSAEvent(start=i, end=i + 5, text="ok") for i in range(3)])
    assert (data["visible_ms"], data["overlap_ms"], data["peak"]) == (7, 5, 3)


def test_no_events():
    assert r.analyze([])["p95_cps"] is None
    for speed in (0, -1, float("inf"), float("nan")):
        with pytest.raises(ValueError):
            r.analyze([], speed)


def test_json(tmp_path):
    doc = s.read(EXAMPLE / "bilingual.srt")
    path = tmp_path / "report.json"
    r.export(r.analyze(doc), path)
    raw = path.read_text("utf8")
    assert "lighthouse" not in raw
    assert json.loads(raw)["visible_ms"] == 6200
    with pytest.raises(FileExistsError):
        r.export({}, path)


def test_example(tmp_path, capsys):
    path = tmp_path / "timing.json"
    r.main([str(EXAMPLE / "bilingual.srt"), "--pause", "500", "--json", str(path)])
    assert "gap 4700 → 5300" in capsys.readouterr().out
    assert path.read_bytes() == (EXAMPLE / "timing.json").read_bytes()
