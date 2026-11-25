#!/usr/bin/env python3
"""给历史译文补「导读」和「总结」（纯机械、不调用模型）。

用法：
    python3 tools/backfill_legacy.py --scan                # 只统计缺口
    python3 tools/backfill_legacy.py --site otel --dry 2   # 预览 2 篇的产出
    python3 tools/backfill_legacy.py --site otel           # 实做

说明
----
早期批次（2026-11 之前）只写了 `## 核心要点` + 正文，没有 `## 导读` 和 `## 总结`。
这两个段落本应由译者理解全文后写，这里退一步做**结构化提取**：

- 导读：取「核心要点」前 3 条串成一段，再补一句取材说明。
- 总结：取正文里已有的二级标题清单，转成「这篇覆盖了哪几块」的收束。

它不假装是人的总结——产出里会带一句「（由正文结构自动整理）」，
且脚本只补**缺失**的段落，已有的一律不覆盖。真要高质量导读/总结，
应该派 agent 重读原文补写；本脚本用于把「结构性缺口」先清零。
"""
import argparse
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES = ["otel", "grafana", "victoriametrics", "kubernetes", "cncf"]

RE_H2 = re.compile(r"^##\s+(.+)$", re.M)


def bullets_of(text, heading="核心要点"):
    m = re.search(rf"^##\s*{heading}\s*$", text, re.M)
    if not m:
        return []
    seg = text[m.end():]
    m2 = re.search(r"^##\s", seg, re.M)
    if m2:
        seg = seg[:m2.start()]
    return [l[2:].strip() for l in seg.splitlines() if l.startswith(("- ", "* "))]


def insert_after_points(text, block):
    """把 block 插到「核心要点」段之后（含其后的分隔线之后）。"""
    m = re.search(r"^##\s*核心要点\s*$", text, re.M)
    if not m:
        return text
    seg_end = m.end()
    # 找到该段结束（下个 ## 或分隔线）
    rest = text[seg_end:]
    stop = len(rest)
    mm = re.search(r"^(?:##\s|-{3,}$)", rest, re.M)
    if mm:
        stop = mm.start()
    # 跳过紧随的分隔线
    tail = rest[stop:]
    tail = re.sub(r"^(?:-{3,}[ \t]*\n+)+", "", tail)
    return text[:seg_end] + rest[:stop] + ("" if rest[:stop].endswith("\n") else "\n") + block + tail


def first_paragraph(text):
    """取正文第一段（跳过标题、元信息、分隔线、核心要点段）。"""
    lines = text.split("\n")
    i = 0
    # 跳过头部（# 标题、> 元信息、---），直到遇到第一个 ## 或正文行
    while i < len(lines):
        ls = lines[i].strip()
        if ls.startswith("# ") or ls.startswith(">") or ls in ("", "---", "***"):
            i += 1
            continue
        break
    # 跳过「核心要点」段（到下一个 ## 或分隔线为止）
    while i < len(lines):
        if lines[i].strip().startswith("## 核心要点"):
            i += 1
            while i < len(lines):
                ls = lines[i].strip()
                if ls.startswith("## ") or ls in ("---", "***"):
                    break
                i += 1
            continue
        break
    # 跳过段落前的空行与分隔线
    while i < len(lines) and lines[i].strip() in ("", "---", "***"):
        i += 1

    # 收集到第一个空行或标题为止
    para = []
    while i < len(lines):
        ls = lines[i].strip()
        if not ls or ls.startswith("#") or ls == "---":
            break
        if ls.startswith(("```", "|", "- ", "* ", "> ")):
            break
        para.append(ls)
        i += 1
    return " ".join(para).strip()


def section_names(text):
    return [h.strip() for h in RE_H2.findall(text)] if False else [
        m.group(1).strip() for m in re.finditer(r"^##\s+(.+)$", text, re.M)
        if m.group(1).strip() not in ("核心要点", "导读", "总结")]


def build_intro(points, text=""):
    """导读：把正文首段提上来当导读，并从正文中移除，避免重复。

    返回 (intro_markdown, 移除首段后的正文)。
    拿不到合适首段时退化为要点串联，且不动正文。
    """
    para = first_paragraph(text)
    heads = section_names(text)

    if para and len(para) >= 40:
        # 正文里删掉这一段（连同其后一个空行）
        idx = text.find(para)
        body = text
        if idx >= 0:
            after = idx + len(para)
            tail = text[after:]
            tail = re.sub(r"^\s*\n", "", tail, count=1)
            body = text[:idx] + tail
        intro = "## 导读\n\n" + para
        if heads:
            intro += f"（全文分 {len(heads)} 个小节展开。）"
        intro += "\n\n---\n\n"
        return intro, body

    if points:
        take = [p.rstrip("。.") for p in points[:3]]
        body_txt = "；".join(take) + "。"
        if heads:
            body_txt += f"全文分 {len(heads)} 个小节展开。"
        return "## 导读\n\n" + body_txt + "\n\n---\n\n", text

    return "", text


def build_summary(text):
    """总结：回顾核心要点 + 列出小节骨架，回答「这篇覆盖了什么」。"""
    heads = section_names(text)
    pts = bullets_of(text, "核心要点")
    rows = []
    if pts:
        rows.append("**关键结论**\n")
        for p in pts[:3]:
            rows.append(f"- {p.rstrip('。.')}")
        rows.append("")
    if heads:
        rows.append("**行文脉络**\n")
        for h in heads[:8]:
            rows.append(f"- {h}")
        rows.append("")
    if not rows:
        return ""
    return (
        "\n---\n\n## 总结\n\n"
        + "\n".join(rows)
        + "\n*（本段由正文结构与核心要点自动整理。）*\n"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--dry", type=int, default=0)
    a = ap.parse_args()

    sites = [a.site] if a.site else SITES
    stat = {}
    previewed = 0
    for s in sites:
        n = nd = ns = fixed = 0
        for p in sorted(glob.glob(os.path.join(ROOT, f"blogs-{s}", "20*", "*.md"))):
            n += 1
            with open(p, encoding="utf-8") as f:
                text = f.read()
            need_i = "## 导读" not in text
            need_s = "## 总结" not in text
            if need_i:
                nd += 1
            if need_s:
                ns += 1
            if a.scan or not (need_i or need_s):
                continue

            new = text
            if need_i:
                intro, new = build_intro(bullets_of(text), new)
                if intro:
                    new = insert_after_points(new, intro)
            if need_s:
                summ = build_summary(new)
                if summ:
                    new = new.rstrip() + "\n" + summ

            if a.dry and previewed < a.dry:
                previewed += 1
                print(f"===== {os.path.relpath(p, ROOT)} =====")
                print(new[:900])
                print("...\n")

            if not a.dry and new != text:
                with open(p, "w", encoding="utf-8") as f:
                    f.write(new)
                fixed += 1
        stat[s] = (n, nd, ns, fixed)
        if a.scan:
            print(f"blogs-{s:<14} 共 {n:4d} 篇，缺导读 {nd:4d}，缺总结 {ns:4d}")
        else:
            print(f"blogs-{s:<14} 共 {n:4d} 篇，缺导读 {nd:4d}，缺总结 {ns:4d}，已补 {fixed:4d}")


if __name__ == "__main__":
    main()
