"""relabel_round_by_oid.py — 按 oid 改标轮次（最可靠：期次唯一）

batch-106 的四个 oid：
  6b065a6101b0ab432ede4760 (11-25)
  6b07a01ed234c4df10076c02 (11-26)
  6b08e1967ded7f35713585cb (11-27)
  6b0943ce8006ecbdc5f9e293 (加更)
其余 batch-99/100/101/102~105 的期次 → 保留原轮次
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
MG = ROOT / "sources" / "05-播客转写" / "_归并"

R4_OIDS = {
    "6b065a6101b0ab432ede4760",
    "6b07a01ed234c4df10076c02",
    "6b08e1967ded7f35713585cb",
    "6b0943ce8006ecbdc5f9e293",
}
EV = re.compile(r"^- \*\*增量（第[二三四]轮 \d{4}-\d{2}-\d{2}）\*\*：(B\d{2}-\d{3})（`([A-Za-z0-9]+)`", re.M)

total = 0
for f in sorted(MG.glob("*.md")):
    t = f.read_text(encoding="utf-8")
    lines = t.splitlines(keepends=True)
    changed = 0
    for i, line in enumerate(lines):
        m = EV.match(line)
        if not m or m.group(2) not in R4_OIDS:
            continue
        new = re.sub(r"增量（第[二三]轮 \d{4}-\d{2}-\d{2}）", "增量（第四轮 2026-11-28）", line, count=1)
        if new != line:
            lines[i] = new
            changed += 1
    if changed:
        t2 = "".join(lines)
        if "第四轮增量并入" not in t2:
            foot = "\n> 第四轮增量并入：batch-106 已并入（2026-11-28）\n\n"
            ins = re.search(r"\n## 三、冲突清单", t2)
            t2 = (t2[:ins.start()] + foot + t2[ins.start():]) if ins else t2.rstrip() + "\n\n" + foot
        f.write_text(t2, encoding="utf-8")
        total += changed
        print(f"  {f.stem}: 改标 {changed} 条")
print(f"\n合计改标 {total} 条")
