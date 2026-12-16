#!/usr/bin/env python3
"""
把 blogs-* 下的译文转换成 Hugo content。

源文件格式（严格四要素）：
    # <中文标题>

    > 原文标题：<English Title>
    > 原文链接：<url>
    > 发布日期：YYYY-MM-DD

    ---

    <正文>

可选「核心要点」段落（放在 --- 之后、正文最前面）：
    ## 核心要点

    - 要点一
    - 要点二

    ---
    <正文继续>

输出：site/content/<section>/<NNN>-<slug>.md，带 YAML frontmatter。
「核心要点」被抽取为 summary_points，并在正文中移除（由模板渲染成高亮框）。
"""
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
CONTENT = os.path.join(SITE, 'content')

SECTIONS = [
    # (目录名, Hugo section 名, 显示标题, 描述, weight)
    ('blogs-otel', 'otel', 'OpenTelemetry',
     'OpenTelemetry 官方博客全文中文翻译', 10),
    ('blogs-grafana', 'grafana', 'Grafana',
     'Grafana Labs 官方博客全文中文翻译', 20),
    ('blogs-victoriametrics', 'victoriametrics', 'VictoriaMetrics',
     'VictoriaMetrics 官方博客全文中文翻译', 30),
    ('blogs-kubernetes', 'kubernetes', 'Kubernetes',
     'Kubernetes 官方博客全文中文翻译', 40),
    ('blogs-cncf', 'cncf', 'CNCF',
     'CNCF 官方博客全文中文翻译', 50),
    ('blogs-clickhouse', 'clickhouse', 'ClickHouse 博客',
     'ClickHouse 官方博客全文中文翻译', 55),
]


# 专题（自研整理，不按年份编号）：notes/<file>.md
# (文件名, 专题组, 组内标题, 排序)
NOTES = [
    ('otel-logs.md', 'otel', 'OpenTelemetry', 1),
    ('otel-qa.md', 'otel', 'OpenTelemetry', 2),
    ('victorialogs-report.md', 'victoriametrics', 'VictoriaMetrics', 3),
    ('victorialogs-qa.md', 'victoriametrics', 'VictoriaMetrics', 4),
    ('victoriametrics-stack.md', 'victoriametrics', 'VictoriaMetrics', 5),
]

# DDIA 读书笔记系列：notes/ddia-chN/index.md → content/ddia/chN.md
DDIA_SERIES = ('ddia', 'DDIA 读书笔记', '《Designing Data-Intensive Applications》第 2 版逐章解读', 55)
DDIA_TITLES = {
    1: '数据系统架构里的取舍',
    2: '定义非功能性需求',
    3: '数据模型与查询语言',
    4: '存储与检索',
    5: '编码与演化',
    6: '复制',
    7: '分片',
    8: '事务',
    9: '分布式系统的麻烦',
    10: '一致性与共识',
    11: '批处理',
    12: '流处理',
    13: '流式系统的哲学',
    14: '做正确的事',
}

RE_TITLE = re.compile(r'^#\s+(.+)$')
RE_META = re.compile(r'^>\s*(原文标题|原文链接|发布日期|原文作者)[：:]\s*(.*)$')
RE_DATE = re.compile(r'^(\d{4})-(\d{2})-(\d{2})')
RE_NO = re.compile(r'^(\d{1,4})-')


def parse(src):
    """解析源文件，返回 (meta_dict, body_lines)"""
    with open(src, encoding='utf-8') as f:
        text = f.read()
    lines = text.split('\n')

    title = ''
    meta = {}
    i = 0
    # 1. 标题
    while i < len(lines):
        m = RE_TITLE.match(lines[i])
        if m:
            title = m.group(1).strip()
            i += 1
            break
        if lines[i].strip():
            break
        i += 1

    # 2. 元信息 blockquote
    while i < len(lines) and not lines[i].strip():
        i += 1
    while i < len(lines):
        line = lines[i].strip()
        m = RE_META.match(line)
        if m:
            meta[m.group(1)] = m.group(2).strip()
            i += 1
        elif not line:
            i += 1
            if meta:
                # 元信息块结束
                if i < len(lines) and not RE_META.match(lines[i].strip()) \
                        and not lines[i].strip().startswith('>'):
                    break
        elif line.startswith('>'):
            i += 1
        else:
            break

    # 3. 跳过分隔线
    while i < len(lines) and lines[i].strip() in ('', '---', '***', '___'):
        i += 1

    body = lines[i:]

    # 4. 抽取「核心要点」
    points = []
    for idx, line in enumerate(body[:40]):
        if re.match(r'^#{1,3}\s*核心要点\s*$', line.strip()):
            j = idx + 1
            while j < len(body) and not body[j].strip():
                j += 1
            while j < len(body):
                s = body[j].strip()
                if re.match(r'^-{3,}$', s) or re.match(r'^#{1,3}\s', s):
                    break
                if s.startswith(('- ', '* ', '+ ')):
                    points.append(s[2:].strip())
                elif s and points and not s.startswith(('|', '>', '`')):
                    points[-1] += ' ' + s
                j += 1
            # 删除该段（含可能跟随的分隔线）
            end = j
            while end < len(body) and (not body[end].strip()
                                       or re.match(r'^-{3,}$', body[end].strip())):
                end += 1
            body = body[:idx] + body[end:] if len(body) > end else body[:idx]
            break

    # 5. 抽取「导读」→ intro（同样从正文移除，避免重复渲染）
    intro = ''
    for idx, line in enumerate(body[:40]):
        if re.match(r'^#{1,3}\s*导读\s*$', line.strip()):
            j = idx + 1
            rows = []
            while j < len(body):
                s = body[j].strip()
                if re.match(r'^-{3,}$', s) or re.match(r'^#{1,3}\s', s):
                    break
                if s:
                    rows.append(s)
                j += 1
            intro = ' '.join(rows)
            end = j
            while end < len(body) and (not body[end].strip()
                                       or re.match(r'^-{3,}$', body[end].strip())):
                end += 1
            body = body[:idx] + body[end:] if len(body) > end else body[:idx]
            break

    return title, meta, points, intro, '\n'.join(body).strip()


def yaml_str(s):
    if s == '' or s is None:
        return '""'
    if re.search(r'^[\s\-?:,\[\]{}#&*!|>\'"%@`]|[\n\t]|:\s|\s#', s):
        return json.dumps(s, ensure_ascii=False)
    return json.dumps(s, ensure_ascii=False)


def emit(dest, title, meta, points, body, extra, intro='', fields=None):
    out = ['---']
    out.append(f'title: {yaml_str(title)}')
    out.append(f'date: {extra["date"]}')
    out.append(f'no: {yaml_str(extra["no"])}')
    out.append(f'source: {yaml_str(extra["source"])}')
    out.append(f'original_title: {yaml_str(meta.get("原文标题", ""))}')
    out.append(f'original_url: {yaml_str(meta.get("原文链接", ""))}')
    out.append(f'slug: {yaml_str(extra["slug"])}')
    if meta.get('原文作者'):
        out.append(f'original_author: {yaml_str(meta["原文作者"])}')
    if intro:
        out.append(f'intro: {yaml_str(intro)}')
    if points:
        out.append('summary_points:')
        for p in points:
            out.append(f'  - {yaml_str(p)}')
    for k, v in (fields or {}).items():
        out.append(f'{k}: {yaml_str(v)}')
    out.append('---')
    out.append('')
    out.append(body)
    out.append('')
    with open(dest, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))






def write_ddia():
    """把 notes/ddia-chN/index.md 输出成站点的「DDIA 读书笔记」系列。

    每章一个页面，另有系列首页按章列出。
    """
    src = os.path.join(ROOT, 'notes')
    if not os.path.isdir(src):
        return 0
    slug, title, desc, weight = DDIA_SERIES
    dest = os.path.join(CONTENT, slug)
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)

    n = 0
    found = []
    for ch in sorted(DDIA_TITLES):
        f = os.path.join(src, f'ddia-ch{ch}', 'index.md')
        if not os.path.exists(f):
            continue
        body = open(f, encoding='utf-8').read()
        # 去掉原文的 H1（站点用 frontmatter title），保留其余
        body = re.sub(r'\A#\s+[^\n]*\n', '', body).lstrip('\n')
        ch_title = f'第 {ch} 章 · {DDIA_TITLES[ch]}'
        with open(os.path.join(dest, f'ch{ch:02d}.md'), 'w', encoding='utf-8') as fo:
            fo.write('---\n')
            fo.write(f'title: {yaml_str(ch_title)}\n')
            fo.write(f'chapter_title: {yaml_str(DDIA_TITLES[ch])}\n')
            fo.write(f'weight: {ch}\n')
            fo.write(f'chapter: {ch}\n')
            fo.write('date: 2026-12-16T00:00:00+08:00\n')
            fo.write('---\n\n')
            fo.write(body)
        found.append((ch, ch_title))
        n += 1

    # 术语表附录
    gloss = os.path.join(src, 'ddia', 'glossary.md')
    if os.path.exists(gloss):
        gb = open(gloss, encoding='utf-8').read()
        gb = re.sub(r'\A#\s+[^\n]*\n', '', gb).lstrip('\n')
        with open(os.path.join(dest, 'glossary.md'), 'w', encoding='utf-8') as go:
            go.write('---\n')
            go.write(f'title: {yaml_str("术语对照表")}\n')
            go.write('weight: 99\n')
            go.write('chapter: 99\n')
            go.write('chapter_title: "术语对照表（附录）"\n')
            go.write('date: 2026-12-17T00:00:00+08:00\n')
            go.write('---\n\n')
            go.write(gb)

    lines = ['---', f'title: {yaml_str(title)}', f'desc: {yaml_str(desc)}',
             f'weight: {weight}', '---', '',
             f'{desc}。', '',
             '## 各章', '',
             '| 章 | 主题 |', '|---:|------|']
    for ch, t in found:
        lines.append(f'| {ch} | [{DDIA_TITLES[ch]}](ch{ch:02d}/) |')
    if os.path.exists(gloss):
        lines.append('| 附录 | [术语对照表](glossary/) |')
    lines += ['', '> 本文是阅读笔记，不是原书译文。凡我补充的解释均标 `💡 补充`。', '']
    with open(os.path.join(dest, '_index.md'), 'w', encoding='utf-8') as fo:
        fo.write('\n'.join(lines))
    print(f'  {slug:16s} {n:5d} (DDIA 笔记)')
    return n


def write_notes():
    """把 notes/ 下的自研长文输出成站点的「专题」栏目。

    与博客译文不同：这些是原创整理、没有原文 URL，也不按年份编号，
    所以直接平铺在 content/notes/<slug>.md，并生成分组的首页。
    """
    src_dir = os.path.join(ROOT, 'notes')
    dest_dir = os.path.join(CONTENT, 'notes')
    if not os.path.isdir(src_dir):
        return 0
    if os.path.isdir(dest_dir):
        shutil.rmtree(dest_dir)
    os.makedirs(dest_dir)

    groups = {}
    n = 0
    for fn_name, grp, grp_title, order in NOTES:
        src = os.path.join(src_dir, fn_name)
        if not os.path.exists(src):
            continue
        t, meta, points, intro, body = parse(src)
        date = meta.get('发布日期', '')
        dm = RE_DATE.match(date)
        iso = f'{dm.group(1)}-{dm.group(2)}-{dm.group(3)}T00:00:00+08:00' if dm else '2026-01-01T00:00:00+08:00'
        slug = fn_name[:-3]
        emit(os.path.join(dest_dir, fn_name), t, meta, points, body, {
            'date': iso, 'no': '', 'source': 'notes', 'slug': slug}, intro=intro)
        groups.setdefault((grp, grp_title), []).append((order, t, slug, date))
        n += 1

    # 专题首页
    lines = ['---', 'title: "专题"', 'desc: "自研整理的技术长文，不属于任何官方博客"',
             'weight: 60', '---', '',
             '这里是与博客译文分开的**原创整理**：围绕某个主题把官方文档、规范与源码分析'
             '汇成一篇长文，不按年份归档，也不对应单篇原文。', '']
    for (grp, grp_title), items in sorted(groups.items()):
        lines.append(f'## {grp_title}')
        lines.append('')
        lines.append('| 标题 | 整理日期 |')
        lines.append('|------|----------|')
        for order, t, slug, date in sorted(items):
            lines.append(f'| [{t}]({slug}/) | {date[:10] if date else "—"} |')
        lines.append('')
    with open(os.path.join(dest_dir, '_index.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print(f'  {"notes":16s} {n:5d} (专题)')
    return n


def main():
    os.makedirs(CONTENT, exist_ok=True)
    total = 0
    stats = {}

    for dirname, section, title, desc, weight in SECTIONS:
        src_dir = os.path.join(ROOT, dirname)
        if not os.path.isdir(src_dir):
            continue
        dest_dir = os.path.join(CONTENT, section)
        if os.path.isdir(dest_dir):
            shutil.rmtree(dest_dir)
        os.makedirs(dest_dir)

        # section 首页
        with open(os.path.join(dest_dir, '_index.md'), 'w', encoding='utf-8') as f:
            f.write('---\n')
            f.write(f'title: {yaml_str(title)}\n')
            f.write(f'desc: {yaml_str(desc)}\n')
            f.write(f'weight: {weight}\n')
            f.write('---\n\n')
            f.write(f'{desc}。按原文发布年份从旧到新编号，编号越大越新。\n')

        n = 0
        for year in sorted(os.listdir(src_dir)):
            ydir = os.path.join(src_dir, year)
            if not re.match(r'^\d{4}$', year) or not os.path.isdir(ydir):
                continue
            for fn in sorted(os.listdir(ydir)):
                if not fn.endswith('.md'):
                    continue
                src = os.path.join(ydir, fn)
                try:
                    t, meta, points, intro, body = parse(src)
                except Exception as e:  # noqa: BLE001
                    print(f'  跳过 {src}: {e}')
                    continue
                if not body:
                    continue
                m = RE_NO.match(fn)
                no = m.group(1) if m else ''
                slug = fn[:-3]
                date = meta.get('发布日期', '')
                dm = RE_DATE.match(date)
                if dm:
                    yy, mm, dd = dm.group(1), dm.group(2), dm.group(3)
                    # 原文常见 "YYYY-MM-00"（只精确到月），补成当月 1 日
                    if dd == '00':
                        dd = '01'
                    if mm == '00':
                        mm, dd = '01', '01'
                    date = f'{yy}-{mm}-{dd}T00:00:00+08:00'
                else:
                    date = f'{year}-01-01T00:00:00+08:00'
                # otel 目录没有编号，文件名只有 slug；同一 slug 会出现在多个年份
                # （gc-elections、kubecon-na 等每年都有）。放在 content 同一层会互相
                # 覆盖导致正文丢失，所以「无编号」的目录按年份再分层：
                #   content/otel/<year>/<slug>.md  →  /otel/<year>/<slug>/
                if no:
                    out_path = os.path.join(dest_dir, fn)
                else:
                    ydir_dest = os.path.join(dest_dir, year)
                    os.makedirs(ydir_dest, exist_ok=True)
                    out_path = os.path.join(ydir_dest, fn)
                emit(out_path, t, meta, points, body, {
                    'date': date, 'no': no, 'source': dirname, 'slug': slug},
                    intro=intro)
                n += 1
        stats[section] = n
        total += n
        print(f'  {section:16s} {n:5d}')

    # ---------- DDIA 读书笔记 ----------
    n_ddia = write_ddia()

    # ---------- 专题（notes/） ----------
    n_notes = write_notes()

    # ---------- 关于页 ----------
    write_about(stats, total)

    print(f'\n合计 {total} 篇译文 + {n_notes} 篇专题 + {n_ddia} 章笔记 -> {CONTENT}')


def write_about(stats, total):
    """生成 /about/：仓库定位、各来源统计、约定与更新方式。"""
    rows = []
    for dirname, section, title, desc, weight in SECTIONS:
        n = stats.get(section, 0)
        rows.append(f'| {title} | `{dirname}/` | {n} |')
    table = "\n".join(rows)

    body = f"""---
title: "关于"
desc: "这个站点是什么、内容从哪来、怎么更新"
---

## 这是什么

一个**中文翻译文档库**：把英文技术博客（OpenTelemetry、Grafana、Kubernetes、CNCF、
VictoriaMetrics 等官方博客）**全文翻译**成简体中文，按来源与年份归档后发布成静态站点。

不是代码仓库，也不是原创博客——**每篇都保留原文标题与原文链接**，方便对照与纠错。

## 内容规模

当前共 **{total}** 篇译文，按来源分布：

| 来源 | 目录 | 篇数 |
|------|------|-----:|
{table}

## 每篇译文的结构

统一采用 **总—分—总**：

1. **核心要点** —— 3–6 条结论式要点，20 秒建立预期
2. **导读** —— 一段话说明这篇在回答什么问题
3. **正文** —— 全文翻译，代码/命令/配置保持原样
4. **总结** —— 收束关键结论、适用边界与容易踩的坑

难懂的概念会补 `> 💡 **译注**`，讲清「为什么」而不是「是什么」；
涉及架构、数据流、组件连接的段落会配 SVG 示意图。

## 目录与编号

- 每个来源一个目录，目录内按**原文发布年份**分子目录
- 文件名形如 `NNNN-slug.md`，编号按发布时间从旧到新**全局递增**，编号越大越新
- 编号**永不重排**：官网下架或改期不会导致已有链接失效

## 怎么更新

新增文章由 `tools/sync.py` 从各官网增量拉取：

```bash
python3 tools/sync.py --check   # 看有几个新的
python3 tools/sync.py           # 同步 + 抓正文 + 生成待办池
```

翻译完成后跑 `tools/verify_batch.py` 质检、`tools/update_readme.py` 刷新索引，
再用 `site/deploy.sh` 构建发布。

## 声明

- 所有原文版权归各原文作者与所属组织（OpenTelemetry / Grafana Labs / CNCF /
  Kubernetes Authors / VictoriaMetrics 等）所有
- 译文仅供学习交流，若与原文有出入以原文为准
- 发现翻译问题欢迎提 issue 或 PR
"""
    dest = os.path.join(CONTENT, 'about')
    os.makedirs(dest, exist_ok=True)
    with open(os.path.join(dest, '_index.md'), 'w', encoding='utf-8') as f:
        f.write(body)
    print(f'  about            {"":5s} (关于页)')


if __name__ == '__main__':
    main()
