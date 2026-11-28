#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""build_fourth_round_maps.py — 生成第四轮（batch-106）各桶映射

判定依据：各桶节点清单（research/_节点清单_<桶>.txt），按「触发同类+动作同类」匹配。
节点编号必须在该桶真实存在（已用 find_targets 核对过命名体系）。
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
START = 2873

# 池编号 → {桶前缀: 目标节点 或 "single:名字"}
J = {
 # ── 11-25 期 ──
 "P2873": {"B10": "M12", "B12": "M11", "B18": "G09"},       # 底部上修 1700-1900
 "P2874": {"B22": "M26"},                                    # 时间窗 16-19 周
 "P2875": {"B12": "M26", "B22": "M12"},                      # 12月3日+12月9日
 "P2876": {"B07": "M28", "B10": "M11", "B12": "M11"},        # 三点定位法
 "P2877": {"B05": "M26", "B16": "M12", "B18": "A08"},        # 科创50补涨
 "P2878": {"B18": "S05", "B22": "M40"},                      # 指数同频
 "P2879": {"B02": "M08", "B03": "M21", "B05": "M13",
           "B07": "M08", "B18": "S08"},                       # 3:1 暂不动
 "P2880": {"B03": "M27", "B07": "M27", "B12": "M27",
           "B16": "M27", "B20": "M44"},                       # 不空仓等（怕踏空）
 "P2881": {"B03": "M17", "B10": "M40", "B16": "M40",
           "B18": "H20", "B20": "M40"},                       # 四楼锁仓
 "P2882": {"B03": "M27", "B12": "M27", "B18": "M27", "B20": "M44"},  # 越跌越加快速回本
 "P2883": {"B07": "M31"},                                     # 不碰题材
 "P2884": {"B20": "M44", "B22": "M62"},                       # 遵循技术、最迟两年
 "P2885": {"B12": "S19", "B13": "M02", "B19": "M40", "B24": "M43"},  # 底部利空是利好
 # ── 11-26 期 ──
 "P2886": {"B12": "M35", "B21": "M19", "B22": "M26"},        # 银行像6月科技
 "P2887": {"B07": "M31", "B09": "M01", "B21": "M19", "B22": "M26"},  # 抱团成交额占比
 "P2888": {"B04": "M06", "B05": "M26", "B12": "M26",
           "B21": "M19", "B22": "M26", "B24": "M12"},         # 国家队被套27点
 "P2889": {"B04": "M03", "B10": "M40", "B18": "M40",
           "B20": "M40", "B21": "M40"},                       # 我和国家队被套差不多
 "P2890": {"B03": "M06", "B10": "M40", "B16": "M40",
           "B18": "G09", "B20": "M44"},                       # 4380 腰斩不必怕
 "P2891": {"B10": "M40", "B12": "M03", "B16": "M40",
           "B18": "M20", "B23": "M12"},                       # 唱空者取关
 "P2892": {"B10": "M12", "B14": "M12", "B16": "M12",
           "B20": "M44", "B22": "M45"},                       # 越跌越满
 "P2893": {"B02": "M08", "B03": "M17", "B05": "M13",
           "B07": "M17", "B09": "M24", "B10": "M12", "B16": "M12"},  # 四到五楼OK
 "P2894": {"B02": "M08", "B20": "M44"},                       # 50%技术50%心态
 "P2895": {"B07": "M22", "B10": "M02", "B11": "M11",
           "B12": "M26", "B20": "M32", "B22": "M26", "B24": "M60"},  # 至少磨两周
 "P2896": {"B14": "M22", "B24": "M60"},                       # 纳指还有10%
 "P2897": {"B21": "single:劝人不上杠杆的资格来自亲身爆仓（15年借钱上杠杆）"},
 "P2898": {"B19": "M41", "B22": "M62"},                       # 三个完整周期
 "P2899": {"B07": "M21", "B20": "M32", "B22": "M62"},         # 新行情伴随爆仓
 "P2900": {"B19": "M40"},                                     # 亏50保50/亏70保30
 # ── 11-27 期 ──
 "P2901": {"B04": "M06", "B12": "M26", "B19": "M40",
           "B21": "M19", "B24": "M60"},                       # 纳指2万-2万2
 "P2902": {"B12": "M26", "B20": "M32", "B22": "M12", "B24": "M12"},  # 12月9日两观察点
 "P2903": {"B01": "M11", "B18": "G09"},                       # 创业板跌幅测算
 "P2904": {"B19": "M40"},                                     # 1400对应71%
 "P2905": {"B07": "M31", "B10": "M40", "B12": "M35",
           "B16": "M40", "B20": "M40", "B21": "M19"},         # 不追热点
 "P2906": {"B09": "M34", "B21": "M19", "B22": "M26"},         # 航展无资金
 "P2907": {"B05": "M26", "B07": "M27", "B12": "M11",
           "B14": "M22", "B18": "A08", "B20": "M20"},         # 以指数为主
 "P2908": {"B18": "J03", "B21": "M19", "B22": "M26"},         # 银行白酒抱团何时结束
 "P2909": {"B04": "M06", "B05": "M13", "B07": "M27", "B21": "M19"},  # 建仓就是买套
 "P2910": {"B03": "M24", "B04": "M07", "B18": "M20",
           "B20": "M23", "B21": "M19"},                       # 短线激进者
 "P2911": {"B10": "M40", "B13": "M19", "B14": "M04",
           "B16": "M40", "B18": "M40", "B22": "M63"},         # 15/21年与这次不同
 "P2912": {"B07": "M23", "B10": "M40", "B18": "G09", "B22": "M63"},  # 低点不断上移
 "P2913": {"B14": "M06", "B18": "G09"},                       # 反弹至少2600
 "P2914": {"B03": "M17", "B07": "M17", "B12": "M13", "B18": "H19"},  # 五六以下可等
 "P2915": {"B03": "M27", "B04": "M06", "B14": "M06",
           "B20": "M44", "B21": "M19", "B22": "M26", "B24": "M60"},  # 最坏1700-1900
 # ── 加更期 ──
 "P2916": {"B03": "M23", "B06": "M19", "B10": "M40", "B22": "M26"},  # 他压力很大
 "P2917": {"B12": "M06", "B20": "M44", "B24": "M60"},         # 不能一扬改三观
 "P2918": {"B02": "M08", "B03": "M16", "B05": "M26",
           "B12": "M19", "B20": "M27"},                       # 底仓不卖、做正T
 "P2919": {"B03": "M11", "B05": "M12", "B07": "M15",
           "B08": "M11", "B16": "M12", "B19": "M14"},         # 踏空等回踩
 "P2920": {"B03": "M27", "B07": "M27", "B18": "H20"},         # 保持四楼的理由
 "P2921": {"B01": "M13", "B02": "M08", "B06": "M19",
           "B20": "M44", "B22": "M63"},                       # 涨缩跌缩最没水平
 "P2922": {"B03": "M17", "B10": "M40", "B12": "M06", "B23": "M12"},  # 1900一半一半
 "P2923": {"B20": "M44"},                                     # 失败打气上涨冷静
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
                                   f" 具体数字：见候选。 原话：> [{ts.group(1) if ts else '00:00:00'}] 见 _规则候选/batch-106",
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
