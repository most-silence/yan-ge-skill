#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""sync_official_list.py — 把 _新期manifest.json 合并进 research/_官方最新15期.json

make_batch_input.py 需要官方列表里的 title/date/duration 才能写出批头。
check_new_episodes.py 只写 manifest（无 date 字段），这里补：
   日期优先用官方 pubDate，旧清单回退到 oid 时间戳及标题。
"""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
OFF = ROOT / "research" / "_官方最新15期.json"
MAN = ROOT / "research" / "_新期manifest.json"
CN = timezone(timedelta(hours=8))


def date_from_oid(oid):
    try:
        return datetime.fromtimestamp(int(oid[:8], 16), CN).strftime("%Y-%m-%d")
    except Exception:
        return None


def date_from_title(t):
    m = re.search(r"(\d{2})\.(\d{1,2})\.(\d{1,2})", t)
    if not m:
        return None
    return f"20{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"


def date_from_publication(value):
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(CN).strftime("%Y-%m-%d")


old = json.loads(OFF.read_text(encoding="utf-8")) if OFF.exists() else []
by = {x["oid"]: x for x in old}
added = 0
for e in json.loads(MAN.read_text(encoding="utf-8")):
    exists = e["oid"] in by
    by[e["oid"]] = {
        "oid": e["oid"],
        "title": e["title"],
        "date": date_from_publication(e.get("pub_date")) or date_from_oid(e["oid"]) or date_from_title(e["title"]) or "无日期",
        "date_source": "official_pubDate" if e.get("pub_date") else "oid_or_title_fallback",
        "pub_date": e.get("pub_date", ""),
        "duration": e.get("duration_sec", 0),
    }
    added += not exists

out = sorted(by.values(), key=lambda x: x.get("date", ""))
OFF.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"合并 {added} 条，文件共 {len(out)} 条")
for x in out[-8:]:
    print(" ", x["date"], x["title"], f"{x['duration']//60} 分")
