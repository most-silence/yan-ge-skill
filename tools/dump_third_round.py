#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""dump_third_round.py — 导出第三轮增量候选（按池编号去重）供父进程判定"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
INC = ROOT / "sources" / "05-播客转写" / "_增量条目"
OUT = ROOT / "research" / "_第三轮候选总表.md"
START = 2824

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


by_pool = defaultdict(lambda: {"cids": [], "buckets": []})
info = {}
for f in sorted(INC.glob("*.md")):
    t = f.read_text(encoding="utf-8")
    marks = [(m.start(), m.group(1)) for m in re.finditer(r"^## (B\d{2}-\d{3})", t, re.M)]
    for i, (pos, cid) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(t)
        body = t[pos:end]
        pm = re.search(r"\*\*P(\d{4})\*\*", body)
        pid = int(pm.group(1)) if pm else 0
        if pid < START:
            continue
        nm = re.search(r"^## B\d{2}-\d{3}\s*·\s*(.+)$", body, re.M)
        oid = re.search(r"期次\s*\|\s*`([A-Za-z0-9]{12,24})`", body)
        ts = re.search(r"`\[(\d{2}:\d{2}:\d{2})\]`", body)
        by_pool[pid]["cids"].append(cid)
        by_pool[pid]["buckets"].append(f.stem.split("-")[0])
        if pid not in info:
            info[pid] = {
                "name": nm.group(1).strip() if nm else "",
                "trigger": field(body, "触发条件") or field(body, "触发"),
                "action": field(body, "动作"),
                "numbers": field(body, "具体数字") or field(body, "数字"),
                "oid": oid.group(1) if oid else "",
                "ts": ts.group(1) if ts else "",
            }

L = ["# 第三轮增量候选总表（P2824 起，按池编号去重）", "",
     f"> 唯一候选 {len(by_pool)} 条，共 {sum(len(v['cids']) for v in by_pool.values())} 个桶位", ""]
for pid in sorted(by_pool):
    v, i = by_pool[pid], info[pid]
    L += [f"## P{pid} · {i['name'][:64]}", "",
          f"- 桶位: {'、'.join(f'{b}/{c}' for b, c in zip(v['buckets'], v['cids']))}",
          f"- 期次: `{i['oid']}` `[{i['ts']}]`",
          f"- 触发: {i['trigger'][:190]}",
          f"- 动作: {i['action'][:240]}",
          f"- 数字: {i['numbers'][:110]}", ""]
OUT.write_text("\n".join(L), encoding="utf-8")
print(f"第三轮候选 {len(by_pool)} 条 → {OUT.name}")
