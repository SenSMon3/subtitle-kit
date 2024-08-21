"""Map a subtitle track onto a new clock using ordered pairs of millisecond offsets."""

from __future__ import annotations

import argparse
from bisect import bisect_right
from copy import deepcopy
import csv
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
import re

import subkit


def milliseconds(token):
    text = str(token).strip()
    if re.fullmatch(r"[0-9]+", text):
        return int(text)
    match = re.fullmatch(r"(\d+):([0-5]\d):([0-5]\d)[.,](\d{1,3})", text)
    if not match:
        raise ValueError(f"invalid timestamp: {text}")
    h, m, s, fraction = match.groups()
    total = int(h) * 3600 + int(m) * 60 + int(s)
    return total * 1000 + int(fraction.ljust(3, "0"))


def anchors(path):
    pairs = []
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        rows = csv.reader(handle, strict=True)
        if next(rows, None) != ["source", "target"]:
            raise ValueError("expected source,target")
        for row in rows:
            if not row:
                continue
            if len(row) != 2:
                raise ValueError(f"line {rows.line_num}: expected two timestamps")
            try:
                pairs.append(tuple(milliseconds(v) for v in row))
            except ValueError as exc:
                raise ValueError(f"line {rows.line_num}: {exc}") from exc
    return pairs


def validate(pairs):
    if not pairs:
        raise ValueError("at least one anchor is required")
    previous = (-1, -1)
    for i, pair in enumerate(pairs, 1):
        if len(pair) != 2 or any(type(x) is not int for x in pair):
            raise ValueError(f"anchor {i}: expected two integer times")
        x, y = pair
        if x <= previous[0] or y <= previous[1]:
            raise ValueError(f"anchor {i}: times must increase on both sides")
        previous = pair


@dataclass(frozen=True)
class Segment:
    source: int
    target: int
    speed: Fraction

    def at(self, stamp):
        return self.target + round((stamp - self.source) * self.speed)


def between(left, right):
    a, b = left
    x, y = right
    return Segment(a, b, Fraction(y - b, x - a))


class Clock:
    def __init__(self, pairs, extend=False):
        self.pairs = tuple(tuple(p) for p in pairs)
        validate(self.pairs)
        self.source, self.target = zip(*self.pairs)
        self.segments = tuple(between(a, b) for a, b in zip(self.pairs, self.pairs[1:]))
        self.extend = extend

    def __call__(self, stamp):
        index = bisect_right(self.source, stamp) - 1
        if 0 <= index < len(self.segments):
            return self.segments[index].at(stamp)
        outer = 0 if index == -1 else -1
        if self.extend and self.segments:
            return self.segments[outer].at(stamp)
        return stamp - self.source[outer] + self.target[outer]


def inverse(clock):
    return Clock([(b, a) for a, b in clock.pairs], extend=clock.extend)


def interval(clock, start, end):
    if end <= start:
        raise ValueError("cue has a nonpositive duration")
    left, right = clock(start), clock(end)
    if right <= 0:
        return None
    left = max(0, left)
    return left, max(left + 1, right)


def transform(doc, clock):
    output = deepcopy(doc)
    kept, dropped = [], []
    for i, cue in enumerate(output, 1):
        if cue.is_comment:
            kept.append(cue)
            continue
        try:
            span = interval(clock, cue.start, cue.end)
        except ValueError as exc:
            raise ValueError(f"cue {i}: {exc}") from exc
        if span is None:
            dropped.append(i)
            continue
        cue.start, cue.end = span
        kept.append(cue)
    if not any(not cue.is_comment for cue in kept):
        raise ValueError("no subtitle left after retiming")
    output.events = kept
    return output, dropped


def describe(clock):
    for i, (a, b) in enumerate(clock.pairs):
        rate = f" × {float(clock.segments[i].speed):.6f}" if i < len(clock.segments) else ""
        yield f"{a} → {b} ms ({b - a:+d}){rate}"


def report(before, after, dropped):
    return {
        "before": len(before),
        "after": len(after),
        "dropped": dropped,
        "warnings_before": subkit.inspect(before),
        "warnings_after": subkit.inspect(after),
    }


def run(source, mapping, out=None, *, extend=False, reverse=False, encoding=None):
    clock = Clock(anchors(mapping), extend=extend)
    if reverse:
        clock = inverse(clock)
    doc = subkit.read(source, encoding)
    mapped, removed = transform(doc, clock)
    if out is not None:
        subkit.write(mapped, out)
    return list(describe(clock)), report(doc, mapped, removed)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("anchors", type=Path)
    cli.add_argument("-o", "--out", type=Path)
    cli.add_argument("--encoding")
    cli.add_argument("--extend", action="store_true")
    cli.add_argument("--reverse", action="store_true")
    a = cli.parse_args(argv)
    try:
        spans, result = run(a.source, a.anchors, a.out, extend=a.extend,
                            reverse=a.reverse, encoding=a.encoding)
    except (ValueError, OSError, LookupError, csv.Error, subkit.subs.exceptions.Pysubs2Error) as exc:
        cli.error(str(exc))
    print(*spans, sep="\n")
    print(f"{result['before']} → {result['after']} cues, dropped {result['dropped']}")
    for warning in result["warnings_after"]:
        print(warning)


if __name__ == "__main__":
    main()
