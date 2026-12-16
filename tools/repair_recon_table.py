#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""repair_recon_table.py — 去重并规范化归并文件末尾的四栏对账表。

背景：2026-12-16 第六轮 apply 时，脚本的「已写」判重拿带桶前缀的 target 去比对，
而对账表里存的是不带前缀的写法，于是同一批 cid 被追加了第二遍（B07 多出 10 条）。
本脚本机械修复：抽出所有 `| Bxx-NNN | → ... |` 单位，target 去桶前缀、按 cid 保留首次出现，
重排成每行 4 组，写回原位置。

用法：python tools/repair_recon_table.py [桶名 ...]   # 不传 = 全部 25 桶
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MERGE = ROOT / "sources" / "05-播客转写" / "_归并"
sys.stdout.reconfigure(encoding="utf-8")

UNIT = re.compile(r"\|\s*(B\d{2}-\d{3})\s*\|\s*→\s*([^|]+?)\s*(?=\||$)")


def fix(bucket: str) -> str:
    f = MERGE / f"{bucket}.md"
    if not f.exists():
        return f"缺文件 {f.name}"
    t = f.read_text(encoding="utf-8")
    lines = t.split("\n")
    # 找出所有属于对账表的行（以 | Bxx-NNN | → 开头）
    idx = [i for i, ln in enumerate(lines) if UNIT.match(ln.strip())]
    if not idx:
        return f"{bucket}: 无对账行"
    head, tail = idx[0], idx[-1]
    pairs, seen = [], set()
    for i in range(head, tail + 1):
        for cid, tgt in UNIT.findall(lines[i]):
            tgt = re.sub(r"^[A-Z]\d{2}-", "", tgt.strip())
            if cid in seen:
                continue
            seen.add(cid)
            pairs.append((cid, tgt))
    # 每行 4 组
    out = []
    for i in range(0, len(pairs), 4):
        chunk = [f"{c} | → {g}" for c, g in pairs[i:i + 4]]
        chunk += [" | "] * (4 - len(chunk))
        out.append("| " + " | ".join(chunk) + " |")
    before = tail - head + 1
    lines[head:tail + 1] = out
    f.write_text("\n".join(lines), encoding="utf-8")
    return f"{bucket}: 对账行 {before} → {len(out)} 行 / {len(pairs)} 条"


def main():
    names = sys.argv[1:]
    if not names:
        names = sorted(p.name[:-3] for p in MERGE.glob("*.md"))
    for n in names:
        print(" ", fix(n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
