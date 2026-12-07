#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""find_phrase.py — 在 clean 稿里检索短语，返回 oid / 标题 / 时间戳 / 上下文

用途：给候选心智模型找逐字原话。判定与编辑分离的老规矩——这里只做检索。
用法：python find_phrase.py "补跌" ["抱团"] ...  或  --limit 3
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TXT = ROOT / "sources" / "05-播客转写" / "audio_txt"
sys.stdout.reconfigure(encoding="utf-8")

ap = argparse.ArgumentParser()
ap.add_argument("words", nargs="+")
ap.add_argument("--limit", type=int, default=4, help="每个词最多给几条")
ap.add_argument("--ctx", type=int, default=1, help="前后各带几行")
a = ap.parse_args()

TS = re.compile(r"^\[(\d{2}:\d{2}:\d{2})\]\s*(.*)$")

for w in a.words:
    hits = []
    for f in sorted(TXT.glob("*._clean.txt")):
        oid = f.name.split("_")[0]
        L = f.read_text(encoding="utf-8").splitlines()
        for i, ln in enumerate(L):
            m = TS.match(ln)
            if not m:
                continue
            if w in m.group(2):
                seg = " ".join(
                    TS.match(x).group(2) for x in L[i : i + 1 + a.ctx] if TS.match(x)
                )
                hits.append((oid, m.group(1), seg))
    print("=" * 70)
    print(f"【{w}】命中 {len(hits)} 条")
    for oid, ts, seg in hits[: a.limit]:
        print(f"  {oid} [{ts}] {seg[:160]}")
