#!/usr/bin/env python3
"""为 ClickHouse 生成待译池（博客 + 文档分开）。

结构与其他站点不同，所以单独一个脚本：

    博客  原文 blogs-clickhouse/.staging/blog-NNNN-<slug>.md
          译文 blogs-clickhouse/<YYYY>/blog-NNNN-<slug>.md
    文档  原文 blogs-clickhouse/.staging/docs/<sec>/NNN-<slug>.md
          译文 blogs-clickhouse/docs/<sec>/NNN-<slug>.md

年份取自原文头部的「发布日期」；文档没有发布日期，按栏目归档。

用法：
    python3 tools/ch_pool.py --status
    python3 tools/ch_pool.py --out .work        # 写 .work/pool-ch-blog.json / pool-ch-docs.json
"""
import argparse
import json
import os
import re
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "blogs-clickhouse")
STAGING = os.path.join(BASE, ".staging")
RE_DATE = re.compile(r"^> 发布日期：(\d{4})", re.M)


def blog_items():
    out = []
    for fn in sorted(os.listdir(STAGING)):
        if not fn.startswith("blog-") or not fn.endswith(".md"):
            continue
        src = os.path.join(STAGING, fn)
        with open(src, encoding="utf-8") as f:
            head = f.read(1500)
        m = RE_DATE.search(head)
        if not m:
            continue
        year = m.group(1)
        dst = f"blogs-clickhouse/{year}/{fn}"
        if os.path.exists(os.path.join(ROOT, dst)):
            continue
        url = re.search(r"^> 原文链接：(\S+)", head, re.M)
        out.append({
            "src": f"blogs-clickhouse/.staging/{fn}",
            "dst": dst,
            "url": url.group(1) if url else "",
            "year": year,
            "slug": fn[:-3],
            "kind": "blog",
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()

    blog = blog_items()
    print(f"博客待译 {len(blog):5d} / 1298")

    if a.out and not a.status:
        os.makedirs(os.path.join(ROOT, a.out), exist_ok=True)
        for name, items in (("ch-blog", blog),):
            p = os.path.join(ROOT, a.out, f"pool-{name}.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump(items, f, ensure_ascii=False, indent=1)
            print(f"  {p}（{len(items)}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
