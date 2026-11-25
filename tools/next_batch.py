#!/usr/bin/env python3
"""列出某站点下一批待译文件（供交接 / 派活使用）。

用法：
    python3 tools/next_batch.py grafana            # 默认 40 篇
    python3 tools/next_batch.py kubernetes 20
    python3 tools/next_batch.py cncf --all         # 只统计，不输出完整列表
    python3 tools/next_batch.py --status           # 五个站点总览

判据：`<site>/.staging/<filename>.md` 存在，但 `<site>/<YYYY>/<filename>.md` 不存在。
文件名含编号（Grafana 4 位、其余 3 位），输出路径直接取 manifest 的 filename 字段。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES = ["otel", "grafana", "victoriametrics", "kubernetes", "cncf"]


def load(site):
    """返回 (站点目录, articles 列表)。

    两种 manifest 形状：
      - {'site': ..., 'articles': [...]}          → grafana / victoriametrics / kubernetes / cncf
      - {'2019': [...], '2021': [...], ...}       → otel（按年份分组，无 filename 字段）
    """
    d = os.path.join(ROOT, f"blogs-{site}")
    with open(os.path.join(d, "_manifest.json"), encoding="utf-8") as f:
        m = json.load(f)
    if isinstance(m, dict) and "articles" in m:
        return d, m["articles"]
    if isinstance(m, dict):  # otel：按年份分组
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
    """返回 [(filename, date, title, url)]，仅 staging 有原文但译文缺失的。"""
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
        out.append((fn, a.get("date", ""), a.get("title", ""), a.get("url", "")))
    out.sort(key=lambda x: x[1])
    return out


def main():
    args = sys.argv[1:]
    if not args or args[0] == "--status":
        print(f"{'site':<16}{'manifest':>10}{'待译':>8}")
        print("-" * 34)
        tot = 0
        for s in SITES:
            n = len(pending(s))
            tot += n
            print(f"blogs-{s:<10}{len(load(s)[1]):>10}{n:>8}")
        print("-" * 34)
        print(f"{'合计':<16}{'':>10}{tot:>8}")
        return

    site = args[0].lstrip("-")
    full = "--all" in args
    nums = [int(x) for x in args[1:] if x.isdigit()]
    limit = 0 if full else (nums[0] if nums else 40)

    items = pending(site)
    d, _ = load(site)
    print(f"# blogs-{site} 待译 {len(items)} 篇，本批 {limit or len(items)} 篇\n")
    for fn, date, title, url in (items if full else items[:limit]):
        year = date[:4]
        print(f"src: blogs-{site}/.staging/{fn}")
        print(f"dst: blogs-{site}/{year}/{fn}")
        print(f"url: {url}")
        print(f"ttl: {title}")
        print()


if __name__ == "__main__":
    main()
