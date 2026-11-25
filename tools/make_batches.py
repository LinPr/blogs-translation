#!/usr/bin/env python3
"""把待译文章切成批次，输出 JSON 供 workflow / subagent 使用。

用法：
    python3 tools/make_batches.py grafana --size 8 --out .work/batches/grafana.json
    python3 tools/make_batches.py --all --size 8 --out .work/batches/all.json
    python3 tools/make_batches.py cncf --size 8 --limit 40   # 只取前 40 篇（=5 批）

输出结构：
    [{"site": "grafana", "section": "grafana", "idx": 0,
      "items": [{"src","dst","url","title","date","year","slug"}, ...]}, ...]

`section` 是 site/static/images/posts/ 下的目录名，与 site/build.py 的 SECTIONS 一致。
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES = ["otel", "grafana", "victoriametrics", "kubernetes", "cncf"]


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


def build(site, size, limit):
    items = pending(site)
    if limit:
        items = items[:limit]
    batches = []
    for i in range(0, len(items), size):
        batches.append({
            "site": site,
            "section": site,
            "idx": i // size,
            "items": items[i:i + size],
        })
    return batches, len(items)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("site", nargs="?", help="站点名；配合 --all 时忽略")
    ap.add_argument("--all", action="store_true", help="所有站点")
    ap.add_argument("--size", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args()

    sites = SITES if a.all else [a.site]
    if not a.status and any(s not in SITES for s in sites):
        sys.exit(f"未知站点，可选：{SITES}")

    all_batches = []
    for s in sites:
        b, n = build(s, a.size, a.limit)
        all_batches.extend(b)
        print(f"blogs-{s:<14} 待译 {n:5d} 篇 → {len(b):4d} 批（每批 {a.size}）",
              file=sys.stderr)
        if a.status:
            continue

    if a.status:
        return

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(all_batches, f, ensure_ascii=False, indent=1)
    print(f"写出 {len(all_batches)} 批 → {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
