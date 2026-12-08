import json, re, io

base = r"E:\AIProjetct\Nothing\眼哥"
cand = open(base + r"\sources\05-播客转写\_增量条目\B03-仓位分层.md", encoding="utf-8").read()
cids = re.findall(r"^## (B03-\d+)", cand, re.M)

t = open(base + r"\research\_节点清单_B03-仓位分层.txt", encoding="utf-8").read()
nodes = set(re.findall(r"^([MS]\d+)\s*·", t, re.M))

d = json.load(open(base + r"\research\_merge_map_B03.json", encoding="utf-8"))
items = d["items"]

errs = []
m_cids = [i["cid"] for i in items]
if len(items) != len(cids):
    errs.append("count mismatch %d vs %d" % (len(items), len(cids)))
if len(set(m_cids)) != len(m_cids):
    errs.append("duplicate cid")
if set(m_cids) != set(cids):
    errs.append("cid set mismatch missing=%s extra=%s" % (set(cids) - set(m_cids), set(m_cids) - set(cids)))
for i in items:
    if i["mode"] == "merge":
        if i["target"] not in nodes:
            errs.append("bad target " + i["cid"] + " " + i["target"])
        if len(i["brief"]) > 40:
            errs.append("long brief %s %d" % (i["cid"], len(i["brief"])))
        if "\n" in i["brief"]:
            errs.append("multiline brief " + i["cid"])
    elif i["mode"] == "single":
        if i["target"] != "单列":
            errs.append("bad single target " + i["cid"])
        if i.get("single_id") != i["cid"]:
            errs.append("single_id mismatch " + i["cid"])
        if len(i.get("single_name", "")) > 14:
            errs.append("long single_name %s %d" % (i["cid"], len(i["single_name"])))
        b = i.get("single_body", "")
        for lab in ("触发：", "动作：", "具体数字："):
            if lab not in b:
                errs.append("missing %s in %s" % (lab, i["cid"]))
    else:
        errs.append("bad mode " + i["cid"])

nm = sum(1 for i in items if i["mode"] == "merge")
ns = sum(1 for i in items if i["mode"] == "single")
print("cids:", len(cids), "items:", len(items), "merge:", nm, "single:", ns)
print("ERRORS:" if errs else "OK", errs)
