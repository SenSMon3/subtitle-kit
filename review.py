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
