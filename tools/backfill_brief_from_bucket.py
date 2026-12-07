#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""backfill_brief_from_bucket.py — 从 _分桶 取动作原文，回填第三轮 139 条空 brief

为什么从 _分桶 取：第三轮映射表已被第四轮覆盖（同名文件），_增量条目 切片也只保留
最新阈值之后的内容。_分桶/<桶>.md 是完整候选全集，任何 cid 都能查到。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
BUCKET = ROOT / "sources" / "05-播客转写" / "_分桶"
MG = ROOT / "sources" / "05-播客转写" / "_归并"
RES = ROOT / "research"

LABELS = ["触发条件", "触发", "动作", "具体数字", "数字", "原话", "边界声明", "跨阶段", "备注"]


def field(body, label):
    m = re.search(r"\*\*" + label + r"\*\*[：:]?", body)
    if not m:
        return ""
    tail = body[m.end():]
    end = len(tail)
    for o in LABELS:
        if o == label:
            continue
        om = re.search(r"\*\*" + o + r"\*\*", tail)
        if om:
            end = min(end, om.start())
    return re.sub(r"\s+", " ", tail[:end]).strip().lstrip("-：:").strip()


# cid → brief（扫全部 _分桶）
cid_brief = {}
for f in BUCKET.glob("*.md"):
    t = f.read_text(encoding="utf-8")
    marks = list(re.finditer(r"^## (B\d{2}-\d{3})", t, re.M))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(t)
        seg = t[m.start():end]
        act = field(seg, "动作")
        nm = re.search(r"^## B\d{2}-\d{3}[^\n]*?·\s*(.+)$", seg, re.M) or \
             re.search(r"^## B\d{2}-\d{3}\s+(.+)$", seg, re.M)
        b = act or (nm.group(1).strip() if nm else "")
        if b:
            cid_brief[m.group(1)] = b[:40]
print(f"_分桶 cid→brief：{len(cid_brief)} 条")

# 重写归并文件里末尾为空的证据行
BT = chr(96)
PAT = re.compile(
    r"^(- \*\*增量（第[二三四]轮 \d{4}-\d{2}-\d{2}）\*\*：(B\d{2}-\d{3})（"
    + BT + r"[A-Za-z0-9]+" + BT + r" " + BT + r"\[\d{2}:\d{2}:\d{2}\]" + BT + r"）——)$")

rewritten = 0
miss = []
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
            miss.append(cid)
            continue
        lines[i] = s + b + "\n"
        changed += 1
    if changed:
        f.write_text("".join(lines), encoding="utf-8")
        rewritten += changed
print(f"重写 {rewritten} 行；仍缺 {len(miss)} 条 {miss[:5]}")

# 同步回填映射表（若有该 cid）
mp_filled = 0
for mp in RES.glob("_merge_map_*.json"):
    d = json.loads(mp.read_text(encoding="utf-8"))
    items = d if isinstance(d, list) else d.get("items", [])
    ch = 0
    for e in items:
        if e.get("mode") == "merge" and not (e.get("brief") or "").strip():
            b = cid_brief.get(e.get("cid"))
            if b:
                e["brief"] = b
                ch += 1
    if ch:
        mp.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
        mp_filled += ch
print(f"映射表补 {mp_filled} 条")
