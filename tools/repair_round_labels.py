#!/usr/bin/env python
"""按 cid 的「原批」修正归并文件里的「增量（第N轮 日期）」标签，并清掉重复证据行。

背景（2026-12-08 事故）：apply_merge_map 的轮次自适应靠「文件里已有第N轮标记」推进，
同一桶被重复 apply 时轮次会一路推到 五/六/七，日期退回兜底值 2026-11-28；
第四轮收尾的 relabel_round_by_oid.py 只认 batch-106 四个 oid，第三轮被误标的行漏掉了。

真值来源：sources/05-播客转写/_分桶/<桶>.md 里每个候选的「原批 / 期次」字段（覆盖全部轮次）。

用法：
  python tools/repair_round_labels.py --dry-run
  python tools/repair_round_labels.py
"""
from __future__ import annotations

import argparse
import collections
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUCKET = ROOT / "sources/05-播客转写/_分桶"
MERGE = ROOT / "sources/05-播客转写/_归并"

EV_RE = re.compile(
    r"^- \*\*增量（第[一二三四五六七]轮 [0-9]{4}-[0-9]{2}-[0-9]{2}）\*\*："
    r"(B\d{2}-\d{3})（`([0-9a-zA-Z]+)`（?",
)
EV_ANY = re.compile(r"^- \*\*增量（第[一二三四五六七]轮 [0-9]{4}-[0-9]{2}-[0-9]{2}）\*\*：(B\d{2}-\d{3})（`([0-9a-zA-Z]+)`", re.M)
CAND_RE = re.compile(r"^## (B\d{2}-\d{3})\s*·", re.M)


def round_of_batch(n: int) -> tuple[str, str] | None:
    if n <= 101:
        return ("二", "2026-11-18")
    if 102 <= n <= 105:
        return ("三", "2026-11-28")
    if n == 106:
        return ("四", "2026-11-28")
    if 107 <= n <= 110:
        return ("五", "2026-12-08")
    if 111 <= n <= 112:
        return ("六", "2026-12-16")
    if n >= 113:
        return ("七", "2026-12-20")
    return None


def build_cid_round() -> tuple[dict[str, tuple[str, str]], dict[str, str]]:
    cid_round: dict[str, tuple[str, str]] = {}
    cid_batch: dict[str, str] = {}
    for f in sorted(BUCKET.glob("*.md")):
        text = f.read_text(encoding="utf-8")
        parts = re.split(r"(?=^## B\d{2}-\d{3}\s*·)", text, flags=re.M)
        for blk in parts:
            m = CAND_RE.match(blk)
            if not m:
                continue
            cid = m.group(1)
            bm = re.search(r"\|\s*原批\s*\|\s*(batch-\d+)", blk)
            if not bm:
                continue
            batch = bm.group(1)
            cid_batch[cid] = batch
            rt = round_of_batch(int(batch.split("-")[1]))
            if rt:
                cid_round[cid] = rt
    return cid_round, cid_batch


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cid_round, cid_batch = build_cid_round()
    print(f"cid 索引：{len(cid_batch)} 条（其中可判轮次 {len(cid_round)} 条）")

    total_fix = total_dup = total_unknown = 0
    for f in sorted(MERGE.glob("*.md")):
        text = f.read_text(encoding="utf-8")
        lines = text.splitlines(keepends=True)
        fix = dup = unknown = 0
        seen: set[str] = set()
        out: list[str] = []
        for ln in lines:
            m = EV_ANY.match(ln)
            if not m:
                out.append(ln)
                continue
            cid = m.group(1)
            if cid in seen:
                dup += 1
                continue
            seen.add(cid)
            rt = cid_round.get(cid)
            if rt is None:
                unknown += 1
                out.append(ln)
                continue
            cn, date = rt
            head, rest = ln.split("**：", 1)
            new = f"- **增量（第{cn}轮 {date}）**：{rest}"
            if new != ln:
                fix += 1
            out.append(new)
        if fix or dup:
            msg = f"  {f.name}: 改标 {fix} / 去重 {dup}"
            if unknown:
                msg += f" / 未识别 {unknown}"
            print(msg)
            if not args.dry_run:
                f.write_text("".join(out), encoding="utf-8")
        total_fix += fix
        total_dup += dup
        total_unknown += unknown

    print(f"合计：改标 {total_fix} 行 / 去重 {total_dup} 行 / 未识别 {total_unknown} 行"
          + ("（dry-run，未写盘）" if args.dry_run else ""))

    counts: collections.Counter = collections.Counter()
    for f in sorted(MERGE.glob("*.md")):
        t = f.read_text(encoding="utf-8")
        for m in re.finditer(r"增量（第([一二三四五六七])轮 ([0-9-]+)）", t):
            counts[(m.group(1), m.group(2))] += 1
    print("轮次分布：", dict(sorted(counts.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
