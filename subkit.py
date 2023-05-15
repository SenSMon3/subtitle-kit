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


def read(path, encoding=None):
    fmt = path.suffix.lower()[1:]
    if fmt not in FORMATS:
        raise ValueError(f"不支持 {fmt}")
    doc = subs.SSAFile.from_string(decode(path.read_bytes(), encoding), format_=fmt)
    if not doc:
        raise ValueError(f"{path.name} 没有可解析的字幕")
    return doc


def write(doc, path):
    fmt = path.suffix.lower()[1:]
    if fmt not in FORMATS:
        raise ValueError("输出扩展名请选择 srt、ass 或 vtt")
    payload = doc.to_string(format_=fmt)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf8", newline="\n") as f:
        f.write(payload)
    print(f"{path.name}    {len(doc)} 条字幕    UTF-8")
