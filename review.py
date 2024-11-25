"""A read-only timing report. All intervals use millisecond half-open bounds."""

from __future__ import annotations

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import unicodedata

import subkit


def visible(text):
    return sum(not c.isspace() and unicodedata.category(c) not in {"Mn", "Cf"}
               for c in unicodedata.normalize("NFC", text))


def cps(cue):
    duration = cue.end - cue.start
    if duration <= 0:
        return None
    return visible(cue.plaintext) * 1000 / duration


def dialogue(doc):
    return sorted(
        ((i, e) for i, e in enumerate(doc, 1) if not e.is_comment and e.end > e.start),
        key=lambda pair: (pair[1].start, pair[0]),
    )


def union(spans):
    result = []
    for a, b in sorted(spans):
        if b <= a:
            continue
        if result and a <= result[-1][1]:
            result[-1] = result[-1][0], max(b, result[-1][1])
        else:
            result.append((a, b))
    return result


def depth(spans):
    changes = Counter()
    for start, end in spans:
        if start < end:
            changes[start] += 1
            changes[end] -= 1
    result = Counter()
    count = previous = 0
    for point in sorted(changes):
        if count:
            result[count] += point - previous
        count += changes[point]
        previous = point
    return dict(sorted(result.items()))


def pauses(spans, limit=1000):
    if limit < 0:
        raise ValueError("negative pause length")
    spans = union(spans)
    return [
        {"start": end, "end": start, "ms": start - end}
        for (_, end), (start, _) in zip(spans, spans[1:]) if start - end >= limit
    ]


def percentile(data, p):
    if not 0 < p <= 1:
        raise ValueError("expected a quantile in (0, 1]")
    series = sorted(data)
    return series[math.ceil(len(series) * p) - 1] if series else None


def fast(rows, limit):
    result = []
    for line, cue in rows:
        speed = cps(cue)
        if speed is not None and speed > limit:
            result.append({"line": line, "start": cue.start, "cps": round(speed, 2)})
    return sorted(result, key=lambda item: (-item["cps"], item["line"]))


def analyze(doc, speed=18.0, pause=1000):
    if not math.isfinite(speed) or speed <= 0:
        raise ValueError("expected a positive reading speed")
    rows = dialogue(doc)
    spans = [(e.start, e.end) for _, e in rows]
    counts = depth(spans)
    p95 = percentile([cps(e) for _, e in rows], 0.95)
    return {
        "dialogue": len(rows),
        "visible_ms": sum(counts.values()),
        "overlap_ms": sum(time for n, time in counts.items() if n > 1),
        "peak": max(counts, default=0),
        "p95_cps": round(p95, 2) if p95 is not None else None,
        "fast": fast(rows, speed),
        "gaps": pauses(spans, pause),
        "warnings": subkit.inspect(doc),
    }


def describe(data):
    yield f"{data['dialogue']} cues · {data['visible_ms']} ms · overlap {data['overlap_ms']} ms"
    yield f"peak {data['peak']} · p95 {data['p95_cps']} chars/s"
    for row in data["fast"]:
        yield f"L{row['line']} at {row['start']} ms: {row['cps']} chars/s"
    for gap in data["gaps"]:
        yield f"gap {gap['start']} → {gap['end']} ms"
    yield from data["warnings"]


def export(data, path):
    with Path(path).open("x", encoding="utf8", newline="\n") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--speed", type=float, default=18)
    cli.add_argument("--pause", type=int, default=1000)
    cli.add_argument("--json", type=Path)
    cli.add_argument("--encoding")
    args = cli.parse_args(argv)
    try:
        data = analyze(subkit.read(args.source, args.encoding), args.speed, args.pause)
        if args.json:
            export(data, args.json)
        print(*describe(data), sep="\n")
    except (OSError, ValueError, LookupError, subkit.subs.exceptions.Pysubs2Error) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
