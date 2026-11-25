#!/usr/bin/env python3
"""从磁盘真实状态重建待办池（自愈）。

为什么需要它：`claim.py` 把条目从池里摘除后，如果那个 agent 崩了，
条目就从池里消失但文件没写出来 —— 静默丢活。这个脚本按
「staging 有原文 && 目标文件不存在」重新扫描，把丢的活找回来。

用法：
    python3 tools/rebuild_pool.py                # 重建全部三个站点
    python3 tools/rebuild_pool.py grafana        # 只重建一个
    python3 tools/rebuild_pool.py --status
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES = ["grafana", "kubernetes", "cncf"]


def load(site):
    d = os.path.join(ROOT, f"blogs-{site}")
    with open(os.path.join(d, "_manifest.json"), encoding="utf-8") as f:
        m = json.load(f)
    if isinstance(m, dict) and "articles" in m:
        return d, m["articles"]
    if isinstance(m, dict):
        arts = []
        for year, items in m.items():
            for a in items:
                a = dict(a)
                a.setdefault("year", year)
                a.setdefault("filename", f"{a.get('slug')}.md")
                arts.append(a)
        return d, arts
    return d, m


def pending(site):
    d, arts = load(site)
    out = []
    for a in arts:
        fn = a.get("filename")
        if not fn:
            continue
        year = str(a.get("year") or (a.get("date") or "")[:4])
        if not os.path.exists(os.path.join(d, ".staging", fn)):
            continue
        if os.path.exists(os.path.join(d, year, fn)):
            continue
        out.append({
            "src": f"blogs-{site}/.staging/{fn}",
            "dst": f"blogs-{site}/{year}/{fn}",
            "url": a.get("url", ""),
            "title": a.get("title", ""),
            "date": a.get("date", ""),
            "year": year,
            "slug": fn[:-3],
        })
    out.sort(key=lambda x: (x["date"], x["dst"]))
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    status = "--status" in sys.argv
    sites = args or SITES

    total = 0
    for s in sites:
        items = pending(s)
        total += len(items)
        if status:
            print(f"blogs-{s:<14} 待译 {len(items):5d}")
            continue
        path = os.path.join(ROOT, ".work", f"pool-{s}.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=1)
        print(f"blogs-{s:<14} 待译 {len(items):5d}  → {path}")
    print(f"{'合计':<18} {total:5d}")


if __name__ == "__main__":
    main()
