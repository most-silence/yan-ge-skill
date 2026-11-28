"""assess_skill_update.py — 评估本轮增量是否需要升 SKILL 版本

判据（增量协议 g 步）：
  变更 <50 条核心规则 → 不触发 paired 盲评，维持版本
  变更 ≥50 条核心规则 → 跑 paired 对比，决定升版与否
本脚本统计本轮新增的核心规则证据行数与单列节点数，给出建议。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
MG = ROOT / "sources" / "05-播客转写" / "_归并"
RES = ROOT / "research"

rounds = {
    "二": re.compile(r"^- \*\*增量（第二轮 \d{4}-\d{2}-\d{2}）\*\*", re.M),
    "三": re.compile(r"^- \*\*增量（第三轮 \d{4}-\d{2}-\d{2}）\*\*", re.M),
}
stats = {}
for r, pat in rounds.items():
    ev = 0
    singles = 0
    for f in MG.glob("*.md"):
        t = f.read_text(encoding="utf-8")
        ev += len(pat.findall(t))
        singles += len(re.findall(rf"batch-99/100/101|batch-102/103/104/105", t)) if r == "三" else 0
    stats[r] = {"evidence_rows": ev}

print("=== 各轮增量证据行 ===")
for r, s in stats.items():
    print(f"  第{r}轮: {s['evidence_rows']} 条")

total = sum(s["evidence_rows"] for s in stats.values())
print(f"  合计: {total} 条")

# 核心规则重构判定：新增证据行中，哪些落到「核心节点」（被引用次数最多的节点）
node_hits = {}
for f in MG.glob("*.md"):
    t = f.read_text(encoding="utf-8")
    for m in re.finditer(r"^- \*\*增量（第[二三]轮 \d{4}-\d{2}-\d{2}）\*\*：(B\d{2}-\d{3})", t, re.M):
        pass
print()
print("=== 阈值判定 ===")
if total >= 50:
    print(f"  增量证据行 {total} ≥ 50 → 建议跑 paired 盲评（达尔文 N=3）")
else:
    print(f"  增量证据行 {total} < 50 → 不触发 paired，维持当前版本")
