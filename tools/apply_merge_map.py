#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""apply_merge_map.py — 把归入映射表确定性地写入归并文件（简单可靠版）

分工：agent 只产出映射 JSON（判断，小写入不会留半成品），
本脚本做机械编辑（追加证据行 + 对账行 + 标记）。脚本不会中途死。

用法：python tools/apply_merge_map.py <桶名>
映射：research/_merge_map_<桶名>.json =
  [{"cid","mode":"merge|single","target":"Mxx"|"Sxx"|"单列",
    "oid","ts","brief", "single_name"(single 时), "single_body"(single 时)}]

幂等：证据行/对账行已存在则跳过该 cid。
"""
import json
import re
import sys
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
MERGE = ROOT / "sources" / "05-播客转写" / "_归并"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("bucket")
    parser.add_argument("--round", type=int)
    parser.add_argument("--date")
    parser.add_argument("--batches")
    args = parser.parse_args()
    bucket = args.bucket
    mp = ROOT / "research" / f"_merge_map_{bucket}.json"
    if not mp.exists():
        print(f"缺映射 {mp.name}"); return 1
    raw = json.loads(mp.read_text(encoding="utf-8"))
    # 兼容两种格式：裸数组，或 {"items"/"entries"/"map":[...]}
    entries = raw if isinstance(raw, list) else (
        raw.get("items") or raw.get("entries") or raw.get("map") or [])

    # 从增量条目文件按 cid 回查真实 oid/ts（agent 常填错）
    # 块切分：每个 ## Bxx-NNN 块内，期次字段取 24 位 oid，证据行取首个 [ts]
    inc_file = ROOT / "sources" / "05-播客转写" / "_增量条目" / f"{bucket}.md"
    oid_ts = {}
    block_meta = {}
    if inc_file.exists():
        bt = chr(96)  # 反引号，避免源码里字面反引号被工具链转义
        blocks = re.split(r"(?=^## B\d{2}-\d{3})", inc_file.read_text(encoding="utf-8"), flags=re.M)
        for b in blocks:
            m = re.match(r"## (B\d{2}-\d{3})", b)
            if not m:
                continue
            oid = re.search(r"期次\s*\|\s*" + bt + r"([A-Za-z0-9]{12,24})" + bt, b)
            ts = re.search(bt + r"\[(\d{2}:\d{2}:\d{2})\]" + bt, b)
            cid = m.group(1)
            quotes = [(qm.group(1), qm.group(2).strip()) for qm in re.finditer(
                r">\s*\[(\d{2}:\d{2}:\d{2})\]\s*(.*?)(?=\s+>\s*\[\d{2}:\d{2}:\d{2}\]|$)", b)]
            batch = re.search(r"原批\s*\|\s*([^\s|]+)", b)
            oid_ts[cid] = (oid.group(1) if oid else "", ts.group(1) if ts else "")
            block_meta[cid] = {"batch": batch.group(1) if batch else "", "quotes": quotes}

    for e in entries:
        cid = e["cid"]
        real_oid, real_ts = oid_ts.get(cid, ("", ""))
        if not re.fullmatch(r"[A-Za-z0-9]{24}", str(e.get("oid", ""))):
            e["oid"] = real_oid or e.get("oid", "")
        ts = re.sub(r"[\[\]]", "", str(e.get("ts", "")))
        if not re.fullmatch(r"\d{2}:\d{2}:\d{2}", ts):
            ts = real_ts
        e["ts"] = ts
        meta = block_meta.get(cid, {})
        e["_quotes"] = meta.get("quotes", [])
        e["_batch"] = meta.get("batch", "")

    f = MERGE / f"{bucket}.md"
    t = f.read_text(encoding="utf-8")

    # target 兼容两种写法：agent 有时写 "B07-M18"（带桶前缀），
    # 而 block_id() 返回的是去掉前缀的 "M18"。统一去前缀再比对。
    for e in entries:
        if e.get("target"):
            e["target"] = re.sub(r"^[A-Z]\d{2}-", "", str(e["target"]).strip())

    # 全局幂等闸门：只有真正落过盘才算重复——
    # ① 已有一条证据行指到该 cid；② 单列节点里已写「归入了：该 cid」。
    # 对账表里出现过 cid 不算（那是旧脚本残留，本轮要补证据行）。
    def _landed(cid):
        return bool(re.search(r"增量（[^）]*）：\s*" + re.escape(cid) + r"（", t)
                    or re.search(r"- \*\*归入了\*\*：" + re.escape(cid) + r"\b", t))
    before = len(entries)
    entries = [e for e in entries if not _landed(e["cid"])]
    n_dup = before - len(entries)
    if n_dup:
        print(f"  ⏭ 已有 {n_dup} 条 cid 已落盘，跳过（幂等）")

    # 节点标题格式：### M01 · / ### B07-M45 · / #### A01 ·（B18 四级）
    NODE_RE = r"^(#{3,4})\s+(?:[A-Z]\d{2}-)?([A-Z]\d+(?:-[A-Z])?)\s*·"

    # 按任意标题切块（#{2,4} 都切）——二级标题「## 三、冲突清单」也必须切，
    # 否则最后一个节点块会把冲突清单+对账表全吞进去，证据行被追加到文件末尾
    # （表现为 verify 报「错位：应在 S003，实际在 S004」）。
    parts = re.split(r"(?=^#{2,4}\s)", t, flags=re.M)

    def block_id(blk):
        m = re.match(r"^#{3,4}\s+(?:[A-Z]\d{2}-)?([A-Z]\d+(?:-[A-Z])?)\s*·", blk)
        return m.group(1) if m else None

    node_ids = {block_id(blk) for blk in parts}
    missing_targets = sorted({e.get("target", "") for e in entries
                              if e.get("mode") == "merge" and e.get("target") not in node_ids})
    if missing_targets:
        print(f"target 不存在，未修改文件：{', '.join(missing_targets)}")
        return 1

    # 证据行按 target 分组
    # 轮次按候选原批映射，避免按文件现有轮次推断错误。
    CN = {"二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7}
    NUM2CN = {v: k for k, v in CN.items()}
    ROUND_META = {
        2: ("2026-11-18", "batch-99/100/101"),
        3: ("2026-11-28", "batch-102/103/104/105"),
        4: ("2026-11-28", "batch-106"),
        5: ("2026-12-08", "batch-107/108/109/110"),
        6: ("2026-12-16", "batch-111/112"),
        7: ("2026-12-20", "batch-113/114"),
    }
    batch_round = {}
    for r, batches in ((2, range(96, 102)), (3, range(102, 106)),
                       (4, (106,)), (5, range(107, 111)),
                       (6, range(111, 113)), (7, range(113, 115))):
        for bnum in batches:
            batch_round[f"batch-{bnum}"] = r
    inferred = {batch_round.get(e.get("_batch")) for e in entries}
    unknown = sorted(str(e.get("_batch")) for e in entries if e.get("_batch") not in batch_round)
    if unknown and args.round is None:
        print(f"未知原批，无法确定轮次：{', '.join(unknown)}")
        return 1
    inferred.discard(None)
    if args.round is not None:
        nxt = args.round
    elif len(inferred) == 1:
        nxt = inferred.pop()
    else:
        print(f"本次候选跨多个轮次，请显式指定 --round：{sorted(inferred)}")
        return 1
    round_tag = f"第{NUM2CN.get(nxt, nxt)}轮"
    round_date, round_batches = ROUND_META.get(nxt, ("2026-11-28", "batch-106"))
    if nxt == 7:
        round_date, round_batches = "2026-12-20", "batch-113/114"
    if args.date:
        round_date = args.date
    if args.batches:
        round_batches = args.batches
    ev_prefix = f"增量（{round_tag} {round_date}）"

    ev_by_target = {}
    for e in entries:
        if e["mode"] != "merge":
            continue
        ev_by_target.setdefault(e["target"], []).append(
            f"- **{ev_prefix}**：{e['cid']}（`{e['oid']}` "
            f"`[{e['ts']}]`）——{e['brief']}")

    n_ev = n_skip = 0
    for i, blk in enumerate(parts):
        bid = block_id(blk)
        if bid and bid in ev_by_target:
            # 幂等：该 target 的第一条证据行已存在就整组跳过
            first = ev_by_target[bid][0]
            if first in blk or re.search(re.escape(round_tag) + r"[^\n]*" + re.escape(bid), blk):
                # 逐条判重
                add = [ln for ln in ev_by_target[bid] if ln not in blk]
            else:
                add = ev_by_target[bid]
            if add:
                parts[i] = blk.rstrip() + "\n" + "\n".join(add) + "\n\n"
                n_ev += len(add)
            else:
                n_skip += len(ev_by_target[bid])
            del ev_by_target[bid]
    # 没匹配到任何块的 target（节点编号写错）
    for tgt, lines in ev_by_target.items():
        print(f"  ⚠️ target {tgt} 无对应节点块，{len(lines)} 条未落")
        n_skip += len(lines)
    t = "".join(parts)

    n_rec = 0
    bprefix = bucket.split("-")[0]  # B07 / B12 / X
    # 分片 agent 各自从 S01 起号会撞：统一改为「桶内现有最大号 +1」自动顺延
    existing_s = [int(x) for x in re.findall(
        r"#{3,4}\s+(?:[A-Z]\d{2}-)?S0*(\d+)\s*·", t)]
    next_s = (max(existing_s) + 1) if existing_s else 1
    sid_map = {}   # agent 的 single_id → 实际分配号（同一片内保持一一对应）
    for e in entries:
        if e["mode"] == "merge":
            continue  # 已处理
        # single：整段追加到「三、冲突清单」前
        sid = e.get("single_id", e["cid"])
        key = (sid, e.get("single_name", ""))   # 同名同号视为同一条（重复候选）
        if key not in sid_map:
            sid_map[key] = f"S{next_s:02d}"
            next_s += 1
        full_id = f"{bprefix}-{sid_map[key]}"
        blk_m = re.search(r"(?ms)^#{3,4}\s+" + re.escape(full_id) + r"\b.*?(?=^#{2,4}|\Z)", t)
        if blk_m:
            blk_txt = blk_m.group(0)
            if e["cid"] in blk_txt:
                n_skip += 1; continue
            # 多条候选共用一个单列节点：把后到的 cid 追加进「归入了」行
            new_blk = re.sub(
                r"(- \*\*归入了\*\*：)([^\n]+)",
                lambda m: m.group(1) + m.group(2).rstrip("。") + "、" + e["cid"],
                blk_txt, count=1)
            t = t.replace(blk_txt, new_blk)
            n_skip += 0
            continue
        body = e.get("single_body", "")
        # 把「触发：…动作：…具体数字：…」散文化成分行（对齐存量节点格式）
        def fmt_line(label, text):
            return f"- **{label}**：{text.strip()}"
        parts_b = []
        reason = ""
        seg_pat = re.compile(r"(触发|触发条件|动作|具体数字|原话|落点|备注)[：:]")
        marks = [(m.group(1), m.start(), m.end()) for m in seg_pat.finditer(body)]
        if marks:
            for k, (lab, s0, e0) in enumerate(marks):
                s1 = marks[k + 1][1] if k + 1 < len(marks) else len(body)
                txt = body[e0:s1].strip().rstrip("。.")
                lab_full = {"触发": "触发条件", "触发条件": "触发条件"}.get(lab, lab)
                if lab_full in ("落点", "备注"):
                    reason = txt          # 落点/备注 → 归到「备注」字段
                    continue
                parts_b.append(fmt_line(lab_full, txt))
        else:
            parts_b.append(fmt_line("触发条件", body))
        # 补齐存量节点必备的四个字段（第一轮单列节点都有）
        parts_b.append("- **跨阶段证据**：R8(1次) — 共 1 期 / 1 条候选")
        quotes = e.get("_quotes", [])
        if quotes:
            quote_text = "\n".join(f"> [{qts}] {qbody}" for qts, qbody in quotes)
            parts_b.append(f"- **代表原话**：\n\n{quote_text}")
        else:
            parts_b.append(
                f"- **代表原话**：**待补** —— 本条候选（{e['cid']}）未附逐字引文；"
                f"缺引文的期次：`{e['oid']}`")
        parts_b.append(f"- **归入了**：{e['cid']}")
        parts_b.append(f"- **备注**：增量单列（{round_batches}，{round_date}）"
                       + (f"：{reason}" if reason else ""))
        node = (f"\n### {full_id} · {e.get('single_name','')}\n\n"
                + "\n".join(parts_b) + "\n")
        ins = re.search(r"\n## 三、冲突清单", t)
        t = (t[:ins.start()] + node + t[ins.start():]) if ins else t.rstrip() + "\n" + node

    # 对账表：四栏追加
    rows = []
    for e in entries:
        sid = e.get("single_id", e["cid"])
        actual_sid = sid_map.get((sid, e.get("single_name", "")), sid)
        tgt = e["target"] if e["mode"] == "merge" else f"单列 {bprefix}-{actual_sid}"
        if f"| {e['cid']} |" in t:   # 对账表内已有该 cid 的行就跳过
            continue
        rows.append(f"{e['cid']} | → {tgt}")
    rec = []
    for i in range(0, len(rows), 4):
        ch = rows[i:i + 4]
        ch += [" | "] * (4 - len(ch))
        rec.append("| " + " | ".join(ch) + " |")
    if rec:
        # 仅插入第四节对账表，避免落入冲突清单或第五节。
        ls = t.rstrip("\n").split("\n")
        sec = next((i for i, ln in enumerate(ls) if ln.startswith("## 四、对账表")), None)
        end = next((i for i in range(sec + 1, len(ls)) if ls[i].startswith("## ")), len(ls)) if sec is not None else len(ls)
        last_tab = next((i for i in range(end - 1, sec or -1, -1)
                         if ls[i].lstrip().startswith("| ")), None)
        if last_tab is None:
            t = t.rstrip() + "\n" + "\n".join(rec) + "\n"
        else:
            ls[last_tab + 1:last_tab + 1] = rec
            t = "\n".join(ls) + "\n"
        n_rec = len(rows)

    # 标记
    n_m = sum(1 for e in entries if e["mode"] == "merge")
    n_s = sum(1 for e in entries if e["mode"] == "single")
    marker = f"{round_tag}增量并入"
    if marker not in t and (n_ev or n_s or n_rec):
        foot = f"\n> {marker}：{n_m} 归入 / {n_s} 单列（{round_batches}，{round_date}）\n\n"
        ins = re.search(r"\n## 三、冲突清单", t)
        t = (t[:ins.start()] + foot + t[ins.start():]) if ins else t.rstrip() + "\n\n" + foot

    f.write_text(t, encoding="utf-8")
    print(f"{bucket}: 证据行+{n_ev} 单列+{n_s} 对账+{n_rec} 跳过{n_skip}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
