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
