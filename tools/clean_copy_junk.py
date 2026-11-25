#!/usr/bin/env python3
"""清理译文中的「复制」抓取残留。

只删除满足「紧邻其后（隔空白行）就是 ``` 围栏」的孤立 `复制` 行 ——
这是站点代码块「Copy」按钮被误抓的典型形态。其余位置的 `复制` 保留不动。

用法：
    python3 tools/clean_copy_junk.py --dry    # 只统计
    python3 tools/clean_copy_junk.py          # 实际修改
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES = ["otel", "grafana", "victoriametrics", "kubernetes", "cncf"]
RE_JUNK = re.compile(r"^\s*(复制|Copy|Copied)\s*$")


def iter_md(site):
    base = os.path.join(ROOT, f"blogs-{site}")
    if not os.path.isdir(base):
        return
    for entry in sorted(os.listdir(base)):
        ydir = os.path.join(base, entry)
        if not (entry.isdigit() and os.path.isdir(ydir)):
            continue
        for fn in sorted(os.listdir(ydir)):
            if fn.endswith(".md"):
                yield os.path.join(ydir, fn)


def clean(text):
    """删除「其后紧跟围栏代码块」的孤立复制行，返回 (新文本, 删除数)。"""
    lines = text.split("\n")
    out, removed, i = [], 0, 0
    while i < len(lines):
        if RE_JUNK.match(lines[i]):
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines) and lines[j].lstrip().startswith("```"):
                removed += 1
                i += 1
                continue
        out.append(lines[i])
        i += 1
    return "\n".join(out), removed


def main():
    dry = "--dry" in sys.argv
    total_files = total_removed = 0
    for site in SITES:
        for p in iter_md(site):
            text = open(p, encoding="utf-8").read()
            new, n = clean(text)
            if n:
                total_files += 1
                total_removed += n
                rel = os.path.relpath(p, ROOT)
                print(f"{'[dry] ' if dry else ''}{rel}: -{n}")
                if not dry:
                    with open(p, "w", encoding="utf-8") as f:
                        f.write(new)
    print(f"\n{'将' if dry else '已'}清理 {total_files} 个文件，共 {total_removed} 行")


if __name__ == "__main__":
    main()
