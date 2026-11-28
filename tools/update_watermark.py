"""update_watermark.py — 按规则池实际规模推进归并水位线"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")

pool = json.loads((ROOT / "sources" / "05-播客转写" / "_规则池.json").read_text(encoding="utf-8"))["rules"]
n = len(pool)
p = ROOT / "research" / "_归并水位线.json"
old = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
p.write_text(json.dumps({
    "merged_through": n,
    "note": "batch-102/103/104/105 已全归并（第三轮），水位线推进至 P" + str(n) + "；下一轮从 P" + str(n + 1) + " 起。",
    "updated": "2026-11-28",
    "previous": old.get("merged_through"),
}, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"水位线 {old.get('merged_through')} → {n}")
