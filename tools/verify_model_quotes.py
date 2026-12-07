#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""verify_model_quotes.py — 核验候选模型里的引文是否逐字出自 clean 稿

规则：
  - 形如  > 「引文」—— `eid` @ [00:11:29]  或  @ [00:11:29]–[00:11:35]
  - 引文里的 …… 与 … 表示省略，按段分别核验
  - 比较前只去掉空白（clean 稿断行会把一句话拆开），其余字符必须完全一致
  - 还要求证据段的起始时间戳 >= 引文标注时间戳（防止张冠李戴）
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TXT = ROOT / "sources" / "05-播客转写" / "audio_txt"
sys.stdout.reconfigure(encoding="utf-8")

src = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "research" / "_new_models.md")
text = src.read_text(encoding="utf-8")

TS = re.compile(r"^\[(\d{2}:\d{2}:\d{2})\]\s*(.*)$")
QUOTE = re.compile(
    r"^>\s*「(.+?)」——\s*`([A-Za-z0-9]+)`\s*@\s*\[(\d{2}:\d{2}:\d{2})\]")

cache = {}


def load(eid):
    if eid in cache:
        return cache[eid]
    fs = list(TXT.glob(f"{eid}*_clean.txt")) + list(TXT.glob(f"{eid}*_clean.txt"))
    if not fs:
        fs = [f for f in TXT.glob("*_clean.txt") if f.name.startswith(eid)]
    if not fs:
        cache[eid] = None
        return None
    L = []
    for ln in fs[0].read_text(encoding="utf-8").splitlines():
        m = TS.match(ln)
        if m:
            L.append((m.group(1), m.group(2)))
    cache[eid] = L
    return L


def norm(s):
    return re.sub(r"\s+", "", s)


ok = bad = 0
for line in text.splitlines():
    m = QUOTE.match(line.strip())
    if not m:
        continue
    quote, eid, ts = m.group(1), m.group(2), m.group(3)
    L = load(eid)
    if L is None:
        print(f"❌ 找不到转写稿：{eid}")
        bad += 1
        continue
    # 从标注时间戳开始拼接全文，用于核验顺序与出处
    idx = next((i for i, (t, _) in enumerate(L) if t >= ts), None)
    if idx is None:
        print(f"❌ 时间戳越界：{eid} {ts}")
        bad += 1
        continue
    blob = norm(" ".join(x for _, x in L[idx:]))
    segs = [s for s in re.split(r"…+", quote) if norm(s)]
    miss = [s for s in segs if norm(s) not in blob]
    if miss:
        print(f"❌ {eid} {ts}")
        for s in miss:
            print(f"     缺：{s}")
        bad += 1
    else:
        ok += 1

print(f"\n逐字节命中 {ok} / {ok + bad}")
sys.exit(0 if bad == 0 else 1)
