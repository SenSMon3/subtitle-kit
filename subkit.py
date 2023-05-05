"""Small subtitle utilities. Output files are always new, encoded as UTF-8."""

import argparse
import subprocess
import sys
from bisect import bisect_left, bisect_right
from pathlib import Path

import pysubs2 as subs

FORMATS = ("srt", "vtt", "ass")


def decode(blob, encoding=None):
    if encoding:
        return blob.decode(encoding)
    if blob.startswith((b"\xff\xfe", b"\xfe\xff")):
        return blob.decode("utf-16")
    try:
        return blob.decode("utf-8-sig")
    except UnicodeDecodeError:
        return blob.decode("gb18030")
