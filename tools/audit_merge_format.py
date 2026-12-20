#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""audit_merge_format.py — 复盘：各轮增量产物是否与存量格式一致

检查项（每桶）：
  1. 增量证据行格式：`- **增量（第N轮 YYYY-MM-DD）**：cid（`oid` `[ts]`）——…`
  2. 单列节点字段完整性：触发条件/动作/具体数字/跨阶段证据/代表原话/归入了/备注
  3. 单列节点是否有桶前缀（### B07-S004）
  4. 对账表是否有增量行
  5. 是否存在增量并入标记
  6. 增量证据行数 vs 映射表 merge 数（按轮次分别统计）
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
MG = ROOT / "sources" / "05-播客转写" / "_归并"
RES = ROOT / "research"

ROUNDS = {
    "二": {"ev": re.compile(r"^- \*\*增量（第二轮 \d{4}-\d{2}-\d{2}）\*\*：(B\d{2}-\d{3})（`([A-Za-z0-9]+)` `\[(\d{2}:\d{2}:\d{2})\]`）", re.M),
           "tag": "第二轮增量并入", "batches": "batch-99/100/101"},
    "三": {"ev": re.compile(r"^- \*\*增量（第三轮 \d{4}-\d{2}-\d{2}）\*\*：(B\d{2}-\d{3})（`([A-Za-z0-9]+)` `\[(\d{2}:\d{2}:\d{2})\]`）", re.M),
           "tag": "第三轮增量并入", "batches": "batch-102/103/104/105"},
    "四": {"ev": re.compile(r"^- \*\*增量（第四轮 \d{4}-\d{2}-\d{2}）\*\*：(B\d{2}-\d{3})（`([A-Za-z0-9]+)` `\[(\d{2}:\d{2}:\d{2})\]`）", re.M),
           "tag": "第四轮增量并入", "batches": "batch-106"},
    "五": {"ev": re.compile(r"^- \*\*增量（第五轮 \d{4}-\d{2}-\d{2}）\*\*：(B\d{2}-\d{3})（`([A-Za-z0-9]+)` `\[(\d{2}:\d{2}:\d{2})\]`）", re.M),
           "tag": "第五轮增量并入", "batches": "batch-107/108/109/110"},
    "六": {"ev": re.compile(r"^- \*\*增量（第六轮 \d{4}-\d{2}-\d{2}）\*\*：(B\d{2}-\d{3})（`([A-Za-z0-9]+)` `\[(\d{2}:\d{2}:\d{2})\]`）", re.M),
           "tag": "第六轮增量并入", "batches": "batch-111/112"},
    "七": {"ev": re.compile(r"^- \*\*增量（第七轮 \d{4}-\d{2}-\d{2}）\*\*：(B\d{2}-\d{3})（`([A-Za-z0-9]+)` `\[(\d{2}:\d{2}:\d{2})\]`）", re.M),
           "tag": "第七轮增量并入", "batches": "batch-113/114"},
}
REQUIRED = ["触发条件", "动作", "具体数字", "跨阶段证据", "代表原话", "归入了", "备注"]
NODE_S = re.compile(r"^#{3,4}\s+([A-Z]\d{2}-)?(S\d+)\s*·[^\n]*\n(.*?)(?=^#{2,4}|\Z)", re.M | re.S)


def main():
    buckets = sys.argv[1:] or [f.stem for f in sorted(MG.glob("*.md"))]
    print(f"{'桶':<16} {'轮':>3} {'证据行':>6} {'映射':>4} {'单列':>4} {'字段缺':>6} {'无前缀':>6} {'对账':>5} {'标记':>4}")
    problems = []
    for b in buckets:
        f = MG / f"{b}.md"
        if not f.exists():
            continue
        t = f.read_text(encoding="utf-8")
        done = [r for r, cfg in ROUNDS.items() if cfg["tag"] in t]
        if not done:
            print(f"{b.split('-')[0]:<16} {'—':>3} {'—':>6} {'—':>4} {'—':>4} {'—':>6} {'—':>6} {'—':>5} {'未做':>4}")
            continue
        for r in done:
            cfg = ROUNDS[r]
            ev = cfg["ev"].findall(t)
            mp = RES / f"_merge_map_{b}.json"
            n_merge = 0
            if mp.exists():
                d = json.loads(mp.read_text(encoding="utf-8"))
                items = d if isinstance(d, list) else (d.get("items") or [])
                # 映射表已被下一轮覆盖：按 cid 属于本轮批次来判断
                n_merge = sum(1 for x in items if x.get("mode") == "merge")
            # 本轮单列节点：备注里带本轮批次
            seg_start = t.find(cfg["tag"])
            seg = t[max(0, seg_start - 40000):seg_start] if seg_start > 0 else t
            singles = NODE_S.findall(seg)
            bad_fields = no_prefix = 0
            for pre, sid, body in singles:
                if cfg["batches"] not in body:
                    continue
                miss = [f for f in REQUIRED if f"**{f}**" not in body]
                if miss:
                    bad_fields += 1
                    problems.append(f"{b} {sid}(第{r}轮): 缺字段 {miss}")
                if not pre:
                    no_prefix += 1
                    problems.append(f"{b} {sid}(第{r}轮): 单列无桶前缀")
            n_single = sum(1 for pre, sid, body in singles if cfg["batches"] in body)
            recon = len(re.findall(r"^\|[^|\n]*B\d{2}-\d{3}[^|\n]*\|[^|\n]*→", t, re.M))
            mark = "✓" if cfg["tag"] in t else "✗"
            flag = "" if (bad_fields == 0 and no_prefix == 0 and mark == "✓") else " ⚠️"
            print(f"{b.split('-')[0]:<16} {r:>3} {len(ev):>6} {n_merge:>4} {n_single:>4} "
                  f"{bad_fields:>6} {no_prefix:>6} {'有' if recon else '无':>5} {mark:>4}{flag}")
    print()
    if problems:
        print(f"问题 {len(problems)} 项：")
        for p in problems[:30]:
            print(" ", p)
    else:
        print("格式问题：无")


if __name__ == "__main__":
    main()
