#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""build_third_round_maps.py — 生成第三轮（batch-102/103/104/105）各桶映射

判定依据：各桶节点清单（research/_节点清单_<桶>.txt）逐条比对「触发同类+动作同类」。
同一池编号在不同桶可落不同节点（桶主题不同）。
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
INC = ROOT / "sources" / "05-播客转写" / "_增量条目"
RES = ROOT / "research"
START = 2824

# 池编号 → {桶前缀: 目标节点 或 "single:名字"}
J = {
 "P2824": {"B03": "M11", "B07": "M11", "B10": "M11", "B16": "M11"},
 "P2825": {"B05": "M26", "B18": "M21"},
 "P2826": {"B09": "M06", "B18": "M40", "B22": "M40"},
 "P2827": {"B07": "M12", "B18": "M41", "B20": "M12"},
 "P2828": {"B22": "M26", "B24": "M35"},
 "P2829": {"B24": "M60"},
 "P2830": {"B07": "single:横盘也是消化：靠深度或靠长度，长期作战"},
 "P2831": {"B07": "M26", "B18": "M26", "B24": "M22"},
 "P2832": {"B05": "M28", "B07": "M28"},
 "P2836": {"B20": "single:天地地天板是情绪分歧点、强度不对要自警"},
 "P2837": {"B20": "single:妖股瓦解是大行情前的标志，可当情绪指标长期跟踪"},
 "P2838": {"B02": "M08", "B03": "M02", "B09": "M02", "B14": "M02"},
 "P2839": {"B10": "M39", "B16": "M12", "B18": "M41"},
 "P2840": {"B07": "single:背驰未形成则技术不支持，先放一放再等"},
 "P2841": {"B07": "M28", "B10": "M40", "B16": "M12", "B20": "M11"},
 "P2842": {"B03": "M06", "B18": "M02"},
 "P2843": {"B09": "M16"},
 "P2844": {"B03": "M40", "B05": "M40", "B07": "M40", "B18": "M40", "B20": "M40", "B24": "M40"},
 "P2845": {"B03": "M04", "B06": "M04", "B12": "M12", "B20": "M04", "B23": "M12"},
 "P2846": {"B12": "M26", "B19": "M26", "B22": "M26", "B23": "M26"},
 "P2847": {"B10": "single:峰值比例法解套测算（4380 基准）",
           "B14": "single:峰值比例法解套测算（4380 基准）",
           "B16": "single:峰值比例法解套测算（4380 基准）",
           "B19": "single:峰值比例法解套测算（4380 基准）"},
 "P2848": {"B01": "single:赌见底反弹的笨打法（07年6124→1664 历史锚）",
           "B12": "single:赌见底反弹的笨打法（07年6124→1664 历史锚）",
           "B14": "single:赌见底反弹的笨打法（07年6124→1664 历史锚）",
           "B19": "single:赌见底反弹的笨打法（07年6124→1664 历史锚）",
           "B22": "single:赌见底反弹的笨打法（07年6124→1664 历史锚）"},
 "P2849": {"B07": "M29", "B18": "M29"},
 "P2850": {"B02": "M08", "B05": "M12", "B06": "M08", "B19": "M12"},
 "P2851": {"B07": "M21", "B22": "M26", "B24": "M12"},
 "P2852": {"B01": "single:灾后重建的反弹源：烧杠杆→敲雪球→捡便宜",
           "B10": "single:灾后重建的反弹源：烧杠杆→敲雪球→捡便宜",
           "B14": "single:灾后重建的反弹源：烧杠杆→敲雪球→捡便宜",
           "B22": "single:灾后重建的反弹源：烧杠杆→敲雪球→捡便宜"},
 "P2853": {"B03": "M40", "B05": "M40", "B07": "M40", "B10": "M40", "B12": "M40", "B18": "M40"},
 "P2854": {"B07": "M19", "B12": "M26", "B13": "M06", "B16": "M19", "B22": "M26"},
 "P2855": {"B05": "single:学费按比例 50% 与亏损分档自查",
           "B13": "single:学费按比例 50% 与亏损分档自查",
           "B16": "single:学费按比例 50% 与亏损分档自查",
           "B19": "single:学费按比例 50% 与亏损分档自查"},
 "P2856": {"B01": "M10", "B03": "M30", "B16": "M31", "B20": "M30"},
 "P2857": {"B07": "M35"},
 "P2858": {"B04": "M06", "B18": "M29", "B20": "M23", "B21": "M23", "B22": "M23"},
 "P2859": {"B03": "M03", "B18": "M03"},
 "P2860": {"B07": "M05", "B22": "M63", "B24": "M60"},
 "P2861": {"B12": "M63", "B14": "M14", "B22": "M63"},
 "P2862": {"B03": "M17", "B07": "M17", "B12": "M17", "B18": "M02", "B20": "M17", "B22": "M17"},
 "P2863": {"B05": "M11", "B10": "M11", "B13": "M02", "B16": "M11", "B18": "M11"},
 "P2864": {"B07": "M40", "B08": "M13", "B10": "M40", "B14": "M40", "B16": "M40", "B18": "M40", "B19": "M40"},
 "P2865": {"B07": "M05", "B12": "M05", "B20": "M05", "B24": "M05"},
 "P2866": {"B07": "M30", "B18": "M30", "B20": "M25", "B22": "M25"},
 "P2867": {"B22": "M04", "B24": "M04"},
 "P2868": {"B03": "M13", "B05": "M13", "B16": "M13", "B18": "M13", "B24": "M13"},
 "P2869": {"B07": "M05", "B09": "M22", "B12": "M05", "B22": "M05", "B24": "M05"},
 "P2870": {"B07": "M25", "B13": "M25", "B18": "M25", "B20": "M25", "B21": "M25", "B24": "M25"},
 "P2871": {"B03": "M02", "B07": "M02", "B09": "M14", "B12": "M02", "B22": "M02"},
 "P2872": {"B07": "M23", "B21": "M23", "B22": "M23"},
}


def main():
    by_bucket = defaultdict(list)
    for f in sorted(INC.glob("*.md")):
        bucket = f.stem
        bpre = bucket.split("-")[0]
        t = f.read_text(encoding="utf-8")
        marks = [(m.start(), m.group(1)) for m in re.finditer(r"^## (B\d{2}-\d{3})", t, re.M)]
        for i, (pos, cid) in enumerate(marks):
            end = marks[i + 1][0] if i + 1 < len(marks) else len(t)
            body = t[pos:end]
            pm = re.search(r"\*\*P(\d{4})\*\*", body)
            if not pm or int(pm.group(1)) < START:
                continue
            pid = f"P{pm.group(1)}"
            dest = J.get(pid, {}).get(bpre)
            if not dest:
                print(f"  ⚠️ 未判定: {bucket} {cid} ({pid})")
                continue
            nm = re.search(r"^## B\d{2}-\d{3}\s*·\s*(.+)$", body, re.M)
            name = nm.group(1).strip() if nm else ""
            oid = re.search(r"期次\s*\|\s*`([A-Za-z0-9]{12,24})`", body)
            ts = re.search(r"`\[(\d{2}:\d{2}:\d{2})\]`", body)
            act = re.search(r"\*\*动作\*\*[^\n]*：?(.{0,60})", body)
            brief = (act.group(1).strip() if act else name)[:40]
            if dest.startswith("single:"):
                by_bucket[bucket].append({
                    "cid": cid, "mode": "single", "oid": oid.group(1) if oid else "",
                    "ts": ts.group(1) if ts else "", "single_id": "S",
                    "single_name": dest[7:],
                    "single_body": f"触发：{name} 动作：见候选 {cid}；桶内无同类节点，按「宁可单列」处理。"
                                   f" 具体数字：见候选。 原话：> [{ts.group(1) if ts else '00:00:00'}] 见 _规则候选/ 对应批次",
                })
            else:
                by_bucket[bucket].append({
                    "cid": cid, "mode": "merge", "target": dest,
                    "oid": oid.group(1) if oid else "", "ts": ts.group(1) if ts else "",
                    "brief": brief,
                })

    for bucket, entries in by_bucket.items():
        out = RES / f"_merge_map_{bucket}.json"
        out.write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
        m = sum(1 for e in entries if e["mode"] == "merge")
        s = len(entries) - m
        print(f"  ✓ {bucket}: {len(entries)} 条（归入{m}/单列{s}）")
    print(f"共 {len(by_bucket)} 桶，{sum(len(v) for v in by_bucket.values())} 条")


if __name__ == "__main__":
    main()
