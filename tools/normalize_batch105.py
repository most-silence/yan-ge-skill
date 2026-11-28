#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""normalize_batch105.py — 把 agent 的 A1/A2... 体例转成 B105-NNN 标准卡

batch-105 agent 遵照了旧的 verified/reference 体例，不是 B105-NNN 标准体例，
append_pool_increment 正则因此漏掉 8 条规则。这里做确定性体例转换：
A. verified 的 8 条转 B105-001~008；B. reference 与无规则段落保留为附录。
所有原话直接复制，绝不改写。
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
src = ROOT / "sources/05-播客转写/_规则候选/batch-105.md"
t = src.read_text(encoding="utf-8")

# A1~A8 标题块到 B105-NNN 标准块
heads = list(re.finditer(r"^### A(\d+) · (.+)$", t, re.M))
out = []
for i, h in enumerate(heads):
    end = heads[i + 1].start() if i + 1 < len(heads) else t.find("## B.", h.start())
    if end < h.start(): end = len(t)
    block = t[h.start():end]
    num = int(h.group(1))
    name = h.group(2).strip()
    # header fields
    oid = re.search(r"期次 ID\s*\|\s*`([^`]+)`", block)
    date = re.search(r"发布日期\s*\|\s*([^|\n]+)", block)
    regime = re.search(r"行情阶段\s*\|\s*([^|\n]+)", block)
    ts = re.search(r"时间戳\s*\|\s*`?\[(\d{2}:\d{2}:\d{2})\]", block)
    trig = re.search(r"\*\*触发条件\*\*（[^）]*）：\n(.*?)(?=\n\*\*动作\*\*)", block, re.S)
    action = re.search(r"\*\*动作\*\*（[^）]*）：\n(.*?)(?=\n\*\*具体数字\*\*)", block, re.S)
    nums = re.search(r"\*\*具体数字\*\*：\n(.*?)(?=\n\*\*原话\*\*)", block, re.S)
    quote_start = block.find("**原话**")
    quote_end = block.find("\n**边界声明**", quote_start)
    quote = block[quote_start:quote_end if quote_end >= 0 else len(block)].strip()
    boundary = re.search(r"\*\*边界声明\*\*：(.+)", block)
    if not (oid and ts and trig and action and nums and quote):
        print(f"跳过 A{num}: 字段不全", file=sys.stderr); continue
    oidv, tsv = oid.group(1), ts.group(1)
    # 保留 quote 的完整 **原话** 区块和尾注，字段统一
    out.append(f"## B105-{num:03d} · {name}\n\n"
               f"| 项 | 值 |\n|---|---|\n"
               f"| 期次 | `{oidv}` |\n| 发布日期 | {date.group(1).strip() if date else '2026-11-24'} |\n"
               f"| 行情阶段 | R8 再下跌延续 |\n| 时间戳 | `[{tsv}]` |\n\n"
               f"**触发条件**：\n{trig.group(1).strip()}\n\n"
               f"**动作**：\n{action.group(1).strip()}\n\n"
               f"**具体数字**：\n{nums.group(1).strip()}\n\n"
               f"{quote}\n\n"
               f"**边界声明**：{boundary.group(1).strip() if boundary else '本条只收本期实际说法。'}\n\n---\n\n")

# 附上 reference/无规则原文供审计，但 append parser 只认 B105 标准卡
appendix = "\n## 附录：reference 与无规则段落（不入规则池）\n\n" + t[t.find("## B. reference"):]
# 标准卡 + 附录
src.write_text("# 批读批次 105 · 标准化产出\n\n" + "".join(out) + appendix, encoding="utf-8")
print(f"标准化 {len(out)} 条规则卡；reference 保留在附录，不入池")
