import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
MG = ROOT / "sources" / "05-播客转写" / "_归并"
RES = ROOT / "research"

total_missing = 0
for mp in sorted(RES.glob("_merge_map_*.json")):
    bucket = mp.stem.replace("_merge_map_", "")
    d = json.loads(mp.read_text(encoding="utf-8"))
    items = d if isinstance(d, list) else (d.get("items") or [])
    if not items:
        continue
    t = (MG / f"{bucket}.md").read_text(encoding="utf-8")
    heads = set(re.findall(r"^#{3,4}\s+(?:[A-Z]\d{2}-)?([A-Z]\d+(?:-[A-Z])?)\s*·", t, re.M))
    missing = [e for e in items if e.get("mode") == "merge" and e.get("target") not in heads]
    # 也检查证据行是否真的在文件里
    not_written = []
    for e in items:
        cid = e.get("cid", "")
        if cid and cid not in t:
            not_written.append(cid)
    if missing or not_written:
        print(f"{bucket}: 目标节点缺失 {len(missing)}，证据行未落 {len(not_written)}")
        for e in missing[:6]:
            print(f"    缺节点 {e['target']} ← {e['cid']}")
        for c in not_written[:6]:
            print(f"    未落 {c}")
        total_missing += len(missing) + len(not_written)
print(f"\n合计问题 {total_missing} 处")
