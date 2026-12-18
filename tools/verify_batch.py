#!/usr/bin/env python3
"""批量质检译文。

用法：
    python3 tools/verify_batch.py                     # 五站点总览
    python3 tools/verify_batch.py grafana             # 只查一个站点
    python3 tools/verify_batch.py grafana -v          # 逐文件列出问题
    python3 tools/verify_batch.py grafana --strict    # 软项也算失败
    python3 tools/verify_batch.py grafana --only-new  # 只查新格式（有导读或总结）

检查项分两类：

硬伤（影响构建 / 明显违规 → 退出码 1）
  - 缺一级标题、缺头部三要素
  - 缺 `## 核心要点`
  - 代码围栏不配对
  - 含「复制」等抓取残留
  - figure 引用的图片文件不存在

软项（质量水位 → 默认只提示）
  - 核心要点 / 总结条数不在 3–6
  - 缺导读、缺总结
  - 缺译注
  - 没有架构图（SVG figure 或 ASCII 图）

历史批次（2026-11-20 之前产出）没有「导读」「总结」，用 `--only-new`
只校验新格式文件，避免噪音。
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES = ["otel", "grafana", "victoriametrics", "kubernetes", "cncf", "clickhouse"]

RE_H_TITLE = re.compile(r"^# \S", re.M)
RE_TITLE_EN = re.compile(r"^> 原文标题：\S", re.M)
RE_URL = re.compile(r"^> 原文链接：<?https?://\S+", re.M)
RE_DATE = re.compile(r"^> 发布日期：\S", re.M)
RE_JUNK = re.compile(r"^(复制|Copy|Copied)$", re.M)
RE_ASCII = re.compile(r"[┌┐└┘├┤┬┴┼─│▶◀▼▲]")
RE_EMPTY = re.compile(r"(本文介绍|作者讨论|这篇文章讲)")
# 图片引用：标准 Markdown `![alt](src)`，也兼容旧的 Hugo 短代码（存量文件）
# 图片引用：Markdown `![alt](src)`（src 可被 <> 包裹），或旧 Hugo 短代码
RE_FIGURE = re.compile(
    r"!\[((?:\\.|[^\]\\])*)\]\(<?([^)\s>]+)>?\)"   # ![alt](src)，alt 允许 \] 转义
    r"|\{\{[<%]\s*figure\s+src\s*=\s*\"([^\"]+)\"",   # 旧 Hugo 短代码
    re.S)


def site_of(path):
    """从文件路径反推站点名（blogs-grafana/2020/x.md → grafana）。"""
    rel = os.path.relpath(path, ROOT)
    head = rel.split(os.sep)[0]
    return head[len("blogs-"):] if head.startswith("blogs-") else head


def iter_md(site):
    """遍历某站点的译文。

    多数站点是 blogs-<site>/<YYYY>/*.md；
    clickhouse 除博客外还有 docs/<栏目>/*.md 两层结构。
    """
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

    if site == "clickhouse":
        droot = os.path.join(base, "docs")
        if os.path.isdir(droot):
            for sec in sorted(os.listdir(droot)):
                sdir = os.path.join(droot, sec)
                if not os.path.isdir(sdir):
                    continue
                for fn in sorted(os.listdir(sdir)):
                    if fn.endswith(".md"):
                        yield os.path.join(sdir, fn)


def bullets_after(text, heading):
    """取出某个二级标题下的 bullet 列表；标题不存在返回 None。"""
    m = re.search(rf"^##\s*{heading}\s*$", text, re.M)
    if not m:
        return None
    seg = text[m.end():]
    m2 = re.search(r"^##\s", seg, re.M)
    if m2:
        seg = seg[:m2.start()]
    return [l for l in seg.splitlines() if l.startswith(("- ", "* "))]


def check(path):
    """返回 (hard, soft)，均为问题描述列表，空 = 通过。"""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    head = "\n".join(text.splitlines()[:10])
    hard, soft = [], []

    if not RE_H_TITLE.search(head):
        hard.append("缺一级标题")
    if not RE_TITLE_EN.search(head):
        hard.append("缺原文标题")
    if not RE_URL.search(head):
        hard.append("缺原文链接")
    if not RE_DATE.search(head):
        hard.append("缺发布日期")

    pts = bullets_after(text, "核心要点")
    if pts is None:
        hard.append("缺核心要点")
    else:
        if not 3 <= len(pts) <= 6:
            soft.append(f"要点{len(pts)}条")
        if RE_EMPTY.search("\n".join(pts)):
            soft.append("要点空话")

    if "## 导读" not in text:
        soft.append("缺导读")

    tail = bullets_after(text, "总结")
    if "## 总结" not in text:
        soft.append("缺总结")
    elif tail:
        # 有的总结用「**小标题** + 列表」组织，顶层 bullet 数可能不在 3–6，
        # 只要块内有内容就不算问题
        seg_start = text.find("## 总结")
        seg = text[seg_start:] if seg_start >= 0 else ""
        rich = bool(re.search(r"^\*\*[^*]+\*\*\s*$", seg, re.M))
        # 原文自带的设计清单/步骤清单可能多于 6 条，且其前有引导句，
        # 这类是原文结构而非译者凑数，放行到 8 条
        guided = bool(re.search(r"(以下|如下|这些|步骤|清单|key .*steps)", seg))
        upper = 8 if guided else 6
        if not rich and not 3 <= len(tail) <= upper:
            soft.append(f"总结{len(tail)}条")

    if text.count("\n```") % 2:
        hard.append("围栏不配对")

    if RE_JUNK.search(text):
        hard.append("复制残留")

    if "💡 **译注**" not in text:
        soft.append("缺译注")

    has_ascii = any(RE_ASCII.search(m.group(1))
                    for m in re.finditer(r"^```[^\n]*\n(.*?)^```$",
                                         text, re.M | re.S))
    figs = []
    for m in RE_FIGURE.finditer(text):
        figs.append(m.group(2) or m.group(3))
    if not has_ascii and not figs:
        soft.append("无图")
    local_figs = []
    for src in figs:
        src = src.strip()
        if re.match(r"^[a-z]+://", src, re.I):
            continue                      # 外链图片（原文自带的），不检查
        rel = src.lstrip("/")
        local_figs.append(src)
        if not os.path.exists(os.path.join(ROOT, rel)):
            hard.append(f"图缺文件:{src}")

    # 生成了 SVG 却没在正文里引用 = 图白画了（pilot 踩过的坑）
    m = re.match(r"^(\d{2,4}-.+?)(?:\.md)?$", os.path.basename(path))
    if m:
        section = site_of(path)
        slug = m.group(1)
        imgdir = os.path.join(ROOT, "images", "posts", section, slug)
        if os.path.isdir(imgdir):
            on_disk = sorted(f for f in os.listdir(imgdir)
                             if f.endswith(".svg"))
            used = {os.path.basename(s) for s in local_figs}
            orphan = [f for f in on_disk if f not in used]
            if orphan:
                hard.append(f"图未引用:{','.join(orphan)}")

    return hard, soft


def main():
    flags = [a for a in sys.argv[1:] if a.startswith("-")]
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    verbose = "-v" in flags or "--verbose" in flags
    strict = "--strict" in flags
    only_new = "--only-new" in flags

    sites = SITES
    if args:
        name = args[0]
        if name.startswith("blogs-"):
            name = name[len("blogs-"):]
        sites = [name.strip("/")]

    tot = tot_h = tot_s = 0
    print(f"{'site':<18}{'检查':>6}{'硬伤':>6}{'软项':>6}  主要问题")
    print("-" * 78)
    for site in sites:
        n = nh = ns = 0
        reasons = {}
        for p in iter_md(site):
            if only_new:
                with open(p, encoding="utf-8") as f:
                    t = f.read()
                if "## 导读" not in t and "## 总结" not in t:
                    continue
            n += 1
            hard, soft = check(p)
            if hard:
                nh += 1
            if soft:
                ns += 1
            if (hard or soft) and verbose:
                rel = os.path.relpath(p, ROOT)
                tag = "H" if hard else "s"
                print(f"  [{tag}] {rel}: {'; '.join(hard + soft)}")
            for x in hard + soft:
                k = re.sub(r":?/images/\S+", ":/images/…", x)
                k = re.sub(r"\d+", "N", k)
                reasons[k] = reasons.get(k, 0) + 1
        top = "  ".join(f"{k}x{v}" for k, v in
                        sorted(reasons.items(), key=lambda kv: -kv[1])[:4])
        print(f"blogs-{site:<12}{n:>6}{nh:>6}{ns:>6}  {top}")
        tot += n
        tot_h += nh
        tot_s += ns
    print("-" * 78)
    print(f"{'合计':<18}{tot:>6}{tot_h:>6}{tot_s:>6}")
    return 1 if (tot_h or (strict and tot_s)) else 0


if __name__ == "__main__":
    sys.exit(main())
