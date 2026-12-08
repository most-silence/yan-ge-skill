import json, re, io, sys

mp = r"E:\AIProjetct\Nothing\眼哥\research\_merge_map_B18-p3.json"
np_ = r"E:\AIProjetct\Nothing\眼哥\research\_节点清单_B18-大盘_指数.txt"

data = json.load(io.open(mp, encoding="utf-8"))
items = data["items"]
ids = set(re.findall(r"^([A-Z]\d\d) ·", io.open(np_, encoding="utf-8").read(), re.M))
# also allow node ids like M12/S08/H30 etc. captured by pattern above
errs = []
if len(items) != 9:
    errs.append("count=%d" % len(items))
want = ["B18-%d" % i for i in range(720, 729)]
got = [it["cid"] for it in items]
if sorted(got) != sorted(want):
    errs.append("cids=%s" % got)
for it in items:
    if it.get("mode") == "merge":
        if it.get("target") not in ids:
            errs.append("%s bad target %s" % (it["cid"], it.get("target")))
        b = it.get("brief", "")
        if not b or len(b) > 40 or "\n" in b:
            errs.append("%s bad brief" % it["cid"])
    elif it.get("mode") == "single":
        if it.get("target") != "单列":
            errs.append("%s target!=单列" % it["cid"])
        body = it.get("single_body", "")
        for tag in ("触发：", "动作：", "具体数字："):
            if tag not in body:
                errs.append("%s missing %s" % (it["cid"], tag))
        name = it.get("single_name", "")
        if not name or len(name) > 14:
            errs.append("%s bad name len=%d" % (it["cid"], len(name)))
        if it.get("single_id") != it["cid"]:
            errs.append("%s single_id mismatch" % it["cid"])
    else:
        errs.append("%s bad mode" % it["cid"])

node_ids = sorted(ids)
print("nodes:", len(node_ids))
print("merges:", sum(1 for i in items if i.get("mode") == "merge"),
      "singles:", sum(1 for i in items if i.get("mode") == "single"))
print("ERRORS:", errs if errs else "none")
print("ALL_OK" if not errs else "FIX_NEEDED")
