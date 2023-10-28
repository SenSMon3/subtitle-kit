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


def inspect(doc):
    seen = set()
    distinct = []
    owner = 0
    previous = None
    warnings = []
    for i, e in enumerate(doc, 1):
        if e.is_comment:
            continue
        if previous is not None and e.start < previous:
            warnings.append((i, f"第 {i} 条未按时间排序"))
        previous = e.start
        if e.end <= e.start:
            warnings.append((i, f"第 {i} 条时长无效"))
            continue
        if not e.plaintext.strip():
            warnings.append((i, f"第 {i} 条为空"))
        key = (e.start, e.end, e.plaintext.strip())
        if key in seen:
            warnings.append((i, f"第 {i} 条重复"))
            continue
        seen.add(key)
        distinct.append((i, e))
    end = -1
    for i, e in sorted(distinct, key=lambda pair: pair[1].start):
        if e.start < end:
            warnings.append(
                (owner, f"第 {owner}、{i} 条重叠 {min(e.end, end) - e.start} ms")
            )
        if e.end > end:
            end = e.end
            owner = i
    return [text for _, text in sorted(warnings, key=lambda item: item[0])]


def clean(doc, trim):
    before = len(doc)
    seen = set()
    kept = []
    for e in sorted(doc, key=lambda e: e.start):
        if e.is_comment:
            kept.append(e)
            continue
        key = (e.start, e.end, e.text.strip())
        if not e.plaintext.strip() or e.start >= e.end or key in seen:
            continue
        seen.add(key)
        kept.append(e)
    doc.events = kept
    lines = [e for e in kept if not e.is_comment]
    changed = 0
    if trim:
        for a, b in zip(lines, lines[1:]):
            if a.start < b.start < a.end:
                a.end = b.start
                changed += 1
    print(f"移除 {before - len(doc)} 条，修剪重叠 {changed} 处")


def shift(doc, ms):
    doc.shift(ms=ms)
    n = len(doc)
    doc.events = [e for e in doc if e.end > 0]
    for e in doc:
        e.start = max(0, e.start)
    if not doc:
        raise ValueError("所有字幕都移到了零点之前，未输出")
    print(f"整体偏移 {ms:+d} ms，越过零点移除 {n - len(doc)} 条")
