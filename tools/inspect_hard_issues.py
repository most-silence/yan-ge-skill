"""inspect_hard_issues.py — 查证 spotcheck 报告的硬问题是否为真问题"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
MG = ROOT / "sources" / "05-播客转写" / "_归并"

for bucket in ["B02-止盈", "B10-压力支撑", "B21-资金_主力", "X-未分桶"]:
    t = (MG / f"{bucket}.md").read_text(encoding="utf-8")
    heads = re.findall(r"^#{3,4}\s+(?:[A-Z]\d{2}-)?([A-Z]\d+(?:-[A-Z])?)\s*·[^\n]*\n(.*?)(?=^#{2,4}|\Z)", t, re.M | re.S)
    no_quote = [n for n, b in heads if "**代表原话**" not in b and "**内容**" not in b]
    missing_fields = []
    for n, b in heads:
        if "**内容**" in b:
            continue  # 第一轮体例
        need = ["**触发条件**", "**动作**", "**跨阶段证据**"]
        miss = [x for x in need if x not in b]
        if miss:
            missing_fields.append((n, miss))
    # 对账表行数
    i = t.rfind("对账表")
    seg = t[i:] if i >= 0 else ""
    rows = sum(1 for line in seg.splitlines() if line.startswith("|") and "→" in line)
    print(f"{bucket}: 节点 {len(heads)}｜无原话 {len(no_quote)}｜缺字段 {len(missing_fields)}｜对账行 {rows}")
    for n in no_quote[:4]:
        print(f"    无原话: {n}")
    for n, miss in missing_fields[:4]:
        print(f"    缺字段: {n} {miss}")
