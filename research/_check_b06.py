import json, re, io, sys

base = r"E:\AIProjetct\Nothing\眼哥"
md = open(base + r"\sources\05-播客转写\_增量条目\B06-减仓_清仓.md", encoding="utf-8").read()
cids = re.findall(r"^## (B06-\d+)", md, re.M)
nodes = {}
for line in open(base + r"\research\_节点清单_B06-减仓_清仓.txt", encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("#"):
        continue
    num = line.split("·")[0].strip()
    nodes[num] = line

data = json.load(open(base + r"\research\_merge_map_B06.json", encoding="utf-8"))
items = data["items"]

errs = []
mapcids = [i["cid"] for i in items]
if len(mapcids) != len(set(mapcids)):
    errs.append("duplicate cid")
if set(mapcids) != set(cids):
    errs.append("cid mismatch: missing=%s extra=%s" % (set(cids) - set(mapcids), set(mapcids) - set(cids)))
if len(items) != len(cids):
    errs.append("count %d != %d" % (len(items), len(cids)))

for i in items:
    if i["mode"] not in ("merge", "single"):
        errs.append(i["cid"] + " bad mode")
    if i["mode"] == "merge":
        if i["target"] not in nodes:
            errs.append(i["cid"] + " target not in list: " + str(i["target"]))
        b = i.get("brief", "")
        if len(b) > 40 or "\n" in b:
            errs.append(i["cid"] + " brief bad len " + str(len(b)))
    else:
        name = i.get("single_name", "")
        if len(name) > 14:
            errs.append(i["cid"] + " name too long " + str(len(name)))
        body = i.get("single_body", "")
        for lab in ("触发：", "动作：", "具体数字："):
            if lab not in body:
                errs.append(i["cid"] + " body missing " + lab)
        if i.get("single_id") != i["cid"]:
            errs.append(i["cid"] + " single_id mismatch")

print("candidates:", len(cids), "items:", len(items))
print("merge:", sum(1 for i in items if i["mode"] == "merge"), "single:", sum(1 for i in items if i["mode"] == "single"))
print("ERRORS:", errs if errs else "none")
