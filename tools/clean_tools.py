"""clean_tools.py — 移除一次性探针/临时脚本（不入库）"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
TOOLS = ROOT / "tools"

ONESHOT = [
    "_probe_anon.py", "_probe_html.py", "_probe_snap.py", "_stat_increment.py",
    "_diag_nodes.py", "fix_batch98_quotes.py", "fix_X072.py", "fix_b12_m34.py",
    "find_targets.py", "insert_quote_ellipses.py", "append_batch105.py",
    "build_remaining_maps_heuristic.py", "check_names.py", "fix_third_round_targets.py",
    "fill_round2_gaps.py", "fill_X_single_fields.py",
]
removed = 0
for name in ONESHOT:
    p = TOOLS / name
    if p.exists():
        p.unlink()
        removed += 1
# 清理 bak 备份
for bak in (ROOT / "sources/05-播客转写/_归并").glob("*.bak"):
    bak.unlink()
    removed += 1
print(f"清理 {removed} 个一次性文件")
