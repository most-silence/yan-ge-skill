# -*- coding: utf-8 -*-
import json, re, sys, io

md_path = r"sources/05-播客转写/_增量条目/B09-量能.md"
node_path = r"research/_节点清单_B09-量能.txt"
map_path = r"research/_merge_map_B09.json"

md = io.open(md_path, encoding="utf-8").read()
nodes_txt = io.open(node_path, encoding="utf-8").read()
data = json.load(io.open(map_path, encoding="utf-8"))

cids = re.findall(r"^## (B09-\d{3})", md, re.M)
items = data["items"]
item_cids = [it["cid"] for it in items]

node_ids = set(re.findall(r"^(M\d{2}|S\d{2}) \u00b7", nodes_txt, re.M))
ok = True

if len(item_cids) != len(set(item_cids)):
    ok = False
    print("FAIL duplicate cid")
if sorted(item_cids) != sorted(cids):
    ok = False
    print("FAIL cid mismatch: md=%d map=%d" % (len(cids), len(item_cids)))
    print("missing:", [c for c in cids if c not in item_cids])
    print("extra:", [c for c in item_cids if c not in cids])

merges = 0
singles = 0
for it in items:
    if it["mode"] == "merge":
        merges += 1
        if it["target"] not in node_ids:
            ok = False
            print("FAIL bad target", it["cid"], it["target"])
        b = it.get("brief", "")
        if not b or len(b) > 40 or "\n" in b:
            ok = False
            print("FAIL brief", it["cid"], len(b))
    elif it["mode"] == "single":
        singles += 1
        sb = it.get("single_body", "")
        for tag in ("触发：", "动作：", "具体数字："):
            if tag not in sb:
                ok = False
                print("FAIL tag missing", it["cid"], tag)
        if it.get("target") != "单列":
            ok = False
            print("FAIL single target", it["cid"])
        if len(it.get("single_name", "")) > 14:
            ok = False
            print("FAIL single_name len", it["cid"], len(it["single_name"]))
    else:
        ok = False
        print("FAIL mode", it["cid"])

print("nodes=%d candidates=%d map=%d merge=%d single=%d" % (len(node_ids), len(cids), len(items), merges, singles))
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
