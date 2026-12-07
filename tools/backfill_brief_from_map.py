#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""backfill_brief_from_map.py — 以映射表为权威，统一回填归并文件里空 brief 的证据行

上一版从 _增量条目 取 brief，但第三轮的 139 条 cid 在 _增量条目 里已被下一轮覆盖
（切片只保留最新阈值之后的内容）。映射表里有完整 brief，直接用它。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
RES = ROOT / "research"
MG = ROOT / "sources" / "05-播客转写" / "_归并"

# 1) cid → brief（映射表权威）
cid_brief = {}
for mp in sorted(RES.glob("_merge_map_*.json")):
    d = json.loads(mp.read_text(encoding="utf-8"))
    for e in (d if isinstance(d, list) else d.get("items", [])):
        cid = e.get("cid")
        b = (e.get("brief") or "").strip()
        if cid and b:
            cid_brief[cid] = b
print(f"映射表 brief 表：{len(cid_brief)} 条")

# 2) 重写归并文件里末尾为空的证据行
BT = chr(96)
PAT = re.compile(
    r"^(- \*\*增量（第[二三四]轮 \d{4}-\d{2}-\d{2}）\*\*：(B\d{2}-\d{3})（"
    + BT + r"[A-Za-z0-9]+" + BT + r" " + BT + r"\[\d{2}:\d{2}:\d{2}\]" + BT + r"）——)$")

rewritten = missing = 0
for f in sorted(MG.glob("*.md")):
    lines = f.read_text(encoding="utf-8").splitlines(keepends=True)
    changed = 0
    for i, ln in enumerate(lines):
        s = ln.rstrip("\n")
        m = PAT.match(s)
        if not m:
            continue
        cid = m.group(2)
        b = cid_brief.get(cid)
        if not b:
            missing += 1
            print(f"  ⚠️ {f.stem} {cid}: 映射表无 brief")
            continue
        lines[i] = s + b + "\n"
        changed += 1
    if changed:
        f.write_text("".join(lines), encoding="utf-8")
        rewritten += changed
print(f"\n重写 {rewritten} 行；映射表缺 {missing} 条")