# -*- coding: utf-8 -*-
import json, io, re, os

base = os.path.dirname(os.path.abspath(__file__))
cand_path = os.path.join(base, "..", "sources", "05-播客转写", "_增量条目", "B11-形态_结构.md")
node_path = os.path.join(base, "_节点清单_B11-形态_结构.txt")
out_path = os.path.join(base, "_merge_map_B11.json")

cands = re.findall(r"^## (B11-\d+)", io.open(cand_path, encoding="utf-8").read(), re.M)
nodes = re.findall(r"^(M\d+|S\d+) ·", io.open(node_path, encoding="utf-8").read(), re.M)

items = [
    {"cid": "B11-305", "mode": "single", "target": "单列", "single_id": "B11-305",
     "single_name": "卖强补弱的板块内换手",
     "single_body": "触发：科创50短期涨太多（两天20点、个股三四十点）时。\n动作：卖0.5成科创50，把钱补到创业板，总仓位保持不变；理由是科创筹码结构不如创业板健康（创业板一路创新低、科创前低未破），且12月有解禁。\n具体数字：卖0.5成；科创50两天20点；半导体设备ETF两天30点。"},
    {"cid": "B11-306", "mode": "merge", "target": "M17",
     "brief": "高位横盘过不去前高也是问题，只减20–40%"},
    {"cid": "B11-307", "mode": "single", "target": "单列", "single_id": "B11-307",
     "single_name": "结构不坏就拿住，坏才走",
     "single_body": "触发：解释为什么盘中波动不改变持仓时。\n动作：因为做的是结构/趋势、筹码都在底部区域，核心结构不出问题就不动，结构出问题才走；不天天换强势方向，看到的强势已是结果不是过程。\n具体数字：无。"},
    {"cid": "B11-308", "mode": "single", "target": "单列", "single_id": "B11-308",
     "single_name": "形态模棱两可就不谈技术",
     "single_body": "触发：听众抱怨他最近不讲技术、不讲板块排名时。\n动作：以形态难以确认为由停讲——大结构究竟是「避访」还是三段右轮的浪一，两边都有证据，模棱两可时讲技术只会误导，等结构确认再说。\n具体数字：无。"},
    {"cid": "B11-309", "mode": "merge", "target": "M07",
     "brief": "回踩深度分两档：深到前低、浅看1200–1300"},
]

with io.open(out_path, "w", encoding="utf-8") as f:
    json.dump({"items": items}, f, ensure_ascii=False, indent=1)

# --- self check ---
data = json.load(io.open(out_path, encoding="utf-8"))
rows = data["items"]
errs = []
if len(rows) != len(cands):
    errs.append("count %d != candidates %d" % (len(rows), len(cands)))
if [r["cid"] for r in rows] != cands:
    errs.append("cid order/mismatch: %s vs %s" % ([r["cid"] for r in rows], cands))
nset = set(nodes)
for r in rows:
    if r["mode"] == "merge":
        if r["target"] not in nset:
            errs.append("bad target %s" % r["target"])
        if len(r["brief"]) > 40:
            errs.append("brief too long %s (%d)" % (r["cid"], len(r["brief"])))
        if "\n" in r["brief"]:
            errs.append("brief multiline %s" % r["cid"])
    else:
        if len(r["single_name"]) > 14:
            errs.append("name too long %s (%d)" % (r["cid"], len(r["single_name"])))
        for tag in ("触发：", "动作：", "具体数字："):
            if tag not in r["single_body"]:
                errs.append("missing %s in %s" % (tag, r["cid"]))
        if r.get("single_id") != r["cid"]:
            errs.append("single_id mismatch %s" % r["cid"])

merges = sum(1 for r in rows if r["mode"] == "merge")
singles = sum(1 for r in rows if r["mode"] == "single")
print("cands=%d nodes=%d items=%d merge=%d single=%d" % (len(cands), len(nodes), len(rows), merges, singles))
print("errors:", errs if errs else "none")
