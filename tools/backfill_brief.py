#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""backfill_brief.py — 回填映射里为空的 brief，并重写证据行

190 条归入记录的 brief 为空（我用批量脚本生成时正则没匹配到动作文本），
导致归并文件里证据行变成 `——` 后面空白，等于没有内容描述。

本脚本：
  1. 从 _增量条目/<桶>.md 里按 cid 取该候选的「动作」字段
  2. 回填到 _merge_map_<桶>.json 的 brief（≤40 字）
  3. 就地替换归并文件里对应证据行的 `——` 后内容
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
INC = ROOT / "sources" / "05-播客转写" / "_增量条目"
RES = ROOT / "research"
MG = ROOT / "sources" / "05-播客转写" / "_归并"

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


def brief_of(seg):
    """优先动作，其次触发+动作，最后名字"""
    act = field(seg, "动作")
    if act:
        return act[:40]
    nm = re.search(r"^## B\d{2}-\d{3}\s*·\s*(.+)$", seg, re.M)
    return (nm.group(1).strip() if nm else "")[:40]


# 1) 建 cid → brief 表
cid_brief = {}
for f in INC.glob("*.md"):
    t = f.read_text(encoding="utf-8")
    marks = list(re.finditer(r"^## (B\d{2}-\d{3})", t, re.M))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(t)
        cid_brief[m.group(1)] = brief_of(t[m.start():end])
print(f"cid→brief 表：{len(cid_brief)} 条")

# 2) 回填映射
filled = 0
for mp in sorted(RES.glob("_merge_map_*.json")):
    d = json.loads(mp.read_text(encoding="utf-8"))
    items = d if isinstance(d, list) else d.get("items", [])
    changed = 0
    for e in items:
        if e.get("mode") != "merge":
            continue
        if (e.get("brief") or "").strip():
            continue
        b = cid_brief.get(e.get("cid"), "")
        if b:
            e["brief"] = b
            changed += 1
    if changed:
        mp.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
        filled += changed
print(f"回填 brief：{filled} 条")

# 3) 就地重写归并文件里空 brief 的证据行
BT = chr(96)
EVLINE = re.compile(r"^(- \*\*增量（第[二三四]轮 \d{4}-\d{2}-\d{2}）\*\*：(B\d{2}-\d{3})（" + BT + r"[A-Za-z0-9]+" + BT + r" " + BT + r"\[\d{2}:\d{2}:\d{2}\]" + BT + r"）——)$")
rewritten = 0
for f in sorted(MG.glob("*.md")):
    lines = f.read_text(encoding="utf-8").splitlines(keepends=True)
    changed = 0
    for i, ln in enumerate(lines):
        s = ln.rstrip("\n")
        m = EVLINE.match(s)
        if not m:
            continue
        cid = m.group(2)
        b = cid_brief.get(cid, "")
        if not b:
            continue
        lines[i] = s + b + "\n"
        changed += 1
    if changed:
        f.write_text("".join(lines), encoding="utf-8")
        rewritten += changed
        print(f"  {f.stem}: 重写 {changed} 行")
print(f"\n合计重写证据行 {rewritten} 行")
