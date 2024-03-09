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
