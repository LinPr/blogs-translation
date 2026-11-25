#!/usr/bin/env python3
"""按磁盘真实状态刷新各站点 README 的统计与篇目表。

用法：
    python3 tools/update_readme.py                # 全部站点
    python3 tools/update_readme.py grafana
    python3 tools/update_readme.py --check        # 只报告差异，不写文件

做三件事：
  1. 把「**共计 N 篇**」改成实际译文数
  2. 刷新篇目表（每篇一行：编号 / 中文标题 / 原文标题 / 日期）
  3. 在文末写一句更新时间

篇目表用 `<!-- ARTICLES:BEGIN -->` / `<!-- ARTICLES:END -->` 包裹，可重复执行。
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES = ["otel", "grafana", "victoriametrics", "kubernetes", "cncf"]
BEGIN = "<!-- ARTICLES:BEGIN -->"
END = "<!-- ARTICLES:END -->"

RE_H1 = re.compile(r"^#\s+(.+)$", re.M)
RE_ORIG = re.compile(r"^>\s*原文标题[：:]\s*(.+)$", re.M)
RE_DATE = re.compile(r"^>\s*发布日期[：:]\s*(.+)$", re.M)


def scan(site):
    base = os.path.join(ROOT, f"blogs-{site}")
    rows = []
    for year in sorted(os.listdir(base)):
        ydir = os.path.join(base, year)
        if not (re.match(r"^\d{4}$", year) and os.path.isdir(ydir)):
            continue
        for fn in sorted(os.listdir(ydir)):
            if not fn.endswith(".md"):
                continue
            with open(os.path.join(ydir, fn), encoding="utf-8") as f:
                t = f.read()
            h1 = RE_H1.search(t)
            orig = RE_ORIG.search(t)
            date = RE_DATE.search(t)
            m = re.match(r"^(\d{1,4})-", fn)
            rows.append({
                "year": year,
                "no": m.group(1) if m else "",
                "file": fn,
                "title": h1.group(1).strip() if h1 else fn[:-3],
                "orig": orig.group(1).strip() if orig else "",
                "date": date.group(1).strip() if date else "",
            })
    return rows


def table(rows):
    if not rows:
        return "_（暂无译文）_\n"
    out = ["| # | 日期 | 中文标题 | 原文标题 |", "|---:|------|---------|---------|"]
    for r in rows:
        no = r["no"] or "—"
        t = r["title"].replace("|", "\\|")
        o = r["orig"].replace("|", "\\|")
        out.append(f"| {no} | {r['date']} | [{t}]({r['year']}/{r['file']}) | {o} |")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("site", nargs="?")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    sites = [a.site] if a.site else SITES
    today = dt.date.today().isoformat()
    for s in sites:
        rows = scan(s)
        if not rows:
            print(f"blogs-{s}: 无译文，跳过")
            continue
        path = os.path.join(ROOT, f"blogs-{s}", "README.md")
        if not os.path.exists(path):
            print(f"blogs-{s}: 无 README，跳过")
            continue
        with open(path, encoding="utf-8") as f:
            text = f.read()

        new = re.sub(r"\*\*共计\s*\d+\s*篇\*\*", f"**共计 {len(rows)} 篇**", text, count=1)

        block = f"{BEGIN}\n\n## 篇目表\n\n{table(rows)}\n{END}"
        if BEGIN in new and END in new:
            new = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END),
                         block, new, flags=re.S)
        else:
            new = new.rstrip() + "\n\n" + block + "\n"

        new = re.sub(r"_最后更新：.*?_\n?$", "", new, flags=re.M).rstrip()
        new += f"\n\n_最后更新：{today}（自动生成，勿手改篇目表）_\n"

        if a.check:
            if new != text:
                print(f"blogs-{s}: 需要更新（译文 {len(rows)} 篇）")
            else:
                print(f"blogs-{s}: 已最新")
            continue

        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
        print(f"blogs-{s}: 已更新，译文 {len(rows)} 篇")


if __name__ == "__main__":
    main()
