import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
INC = ROOT / "sources" / "05-播客转写" / "_分桶"

for bucket, rng in [("B12-底部判断", range(371, 391)), ("B08-均线系统", range(375, 383))]:
    t = (INC / f"{bucket}.md").read_text(encoding="utf-8")
    marks = list(re.finditer(r"^## (B\d{2}-\d{3})\s+·", t, re.M))
    print(f"\n=== {bucket} ===")
    for i, m in enumerate(marks):
        cid = m.group(1)
        n = int(cid.split("-")[1])
        if n not in rng:
            continue
        end = marks[i + 1].start() if i + 1 < len(marks) else len(t)
        seg = t[m.start():end]
        pid = re.search(r"\*\*P(\d{4})\*\*", seg)
        name = re.search(r"^## B\d{2}-\d{3}\s+·\s*(.+)$", seg, re.M)
        print(f"  {cid}  P{pid.group(1) if pid else '???'}  {name.group(1)[:48] if name else ''}")
