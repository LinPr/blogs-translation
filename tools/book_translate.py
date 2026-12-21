#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把一本 PDF 书按章翻译成中文 Markdown（跑在本地，用自己的 API key）。

设计原则
--------
1. **只处理你自己拥有的 PDF**，产出也只留在你本机。
2. **按章输出**：一章一个 md，放在 `--out` 指定的目录。
3. **断点续传**：每段译文单独缓存，中断后重跑不会重复计费。
4. **术语保留英文**：技术术语不硬翻，首次出现给「英语（中文）」。
5. **不编造**：只翻译原文，不增删观点；图表位置用占位说明标注。

用法
----
    # 1) 先看要花多少（不调用 API）
    python3 tools/book_translate.py --pdf "<PDF 路径>" --estimate

    # 2) 配置接口（任何 OpenAI 兼容的都可以：DeepSeek / Kimi / 本地 vLLM / Ollama）
    export TR_BASE_URL=https://api.deepseek.com/v1
    export TR_API_KEY=sk-xxxx
    export TR_MODEL=deepseek-chat

    # 3) 翻某一章（从 1 开始）
    python3 tools/book_translate.py --pdf "<PDF 路径>" --chapter 1

    # 4) 一次翻多章
    python3 tools/book_translate.py --pdf "<PDF 路径>" --chapters 1-14

    # 5) 只抽文本、先看看清洗效果
    python3 tools/book_translate.py --pdf "<PDF 路径>" --chapter 1 --dump-text
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

# ---------------------------------------------------------------- 配置

BASE_URL = os.environ.get('TR_BASE_URL', 'https://api.openai.com/v1').rstrip('/')
API_KEY = os.environ.get('TR_API_KEY', '')
MODEL = os.environ.get('TR_MODEL', 'gpt-4o-mini')
OUT_DIR = os.environ.get('TR_OUT', 'book_zh')
CACHE_DIR = os.environ.get('TR_CACHE', '.work/tr-cache')

CHUNK_CHARS = int(os.environ.get('TR_CHUNK', '1800'))   # 每次请求的原文长度
TEMPERATURE = float(os.environ.get('TR_TEMP', '0.2'))

SYSTEM_PROMPT = """你是一位资深技术书籍译者，负责把英文技术书译成简体中文。

严格遵守：
1. 只翻译，不增删、不总结、不评论。原文说什么就译什么。
2. 专业术语保留英文原词，首次出现写成 `English（中文）`，之后只用英文。
   例：write skew（写偏斜）、shard（分片）、quorum（法定人数）。
   没有通行中文译法的术语（如 fencing token）保留英文，不加中文。
3. 代码、命令、配置、URL、产品名、函数名一律原样保留。
4. 保持原文的标题层级、列表、表格、引用块结构。
5. 原文中的图表无法翻译，用 `〔图 X-Y：保留原文图表，请对照原书〕` 占位。
6. 脚注、参考文献编号保留原样。
7. 译文要通顺、符合中文技术书表达习惯，避免翻译腔。
8. 如果原文某段不完整（在分页处被切断），照实翻译，不要补全。

只输出译文，不要任何前言、说明或 Markdown 代码围栏。"""


# ---------------------------------------------------------------- PDF 处理

def pdf_pages(pdf: str) -> int:
    out = subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout
    m = re.search(r'Pages:\s+(\d+)', out)
    if not m:
        sys.exit('读不到 PDF 页数，检查 pdfinfo 是否可用')
    return int(m.group(1))


def page_text(pdf: str, page: int) -> str:
    r = subprocess.run(['pdftotext', '-f', str(page), '-l', str(page), '-layout', pdf, '-'],
                       capture_output=True, text=True)
    return r.stdout


def find_chapters(pdf: str, total: int) -> dict[int, tuple[int, int]]:
    """扫描 'CHAPTER N' 页眉，返回 {章号: (起始PDF页, 结束PDF页)}。"""
    starts: dict[int, int] = {}
    for p in range(1, total + 1):
        t = page_text(pdf, p)
        m = re.search(r'^\s*CHAPTER\s+(\d{1,2})\s*$', t, re.M)
        if m:
            ch = int(m.group(1))
            if ch not in starts:
                starts[ch] = p
    if not starts:
        return {}
    ordered = sorted(starts.items(), key=lambda kv: kv[1])
    ranges: dict[int, tuple[int, int]] = {}
    for i, (ch, start) in enumerate(ordered):
        end = ordered[i + 1][1] - 1 if i + 1 < len(ordered) else total
        ranges[ch] = (start, end)
    return ranges


# ---------------------------------------------------------------- 文本清洗

RE_PAGE_NO = re.compile(r'^\s*\d{1,3}\s*$')
RE_RUNNING = re.compile(r'^\s*\d{1,3}\s*\|\s*Chapter\b|^\s*Chapter\s+\d+.*\|\s*\d{1,3}\s*$')
RE_FIG = re.compile(r'^\s*Figure\s+(\d+-\d+)\.\s*(.*)$')


def clean_pages(pages: list[str]) -> str:
    """去掉页码、书眉，修掉断词，合并段落。"""
    out: list[str] = []
    for txt in pages:
        lines = txt.split('\n')
        keep = []
        for ln in lines:
            if RE_PAGE_NO.match(ln):
                continue
            if RE_RUNNING.search(ln):
                continue
            keep.append(ln.rstrip())
        out.extend(keep)
        out.append('')          # 页边界视作段落边界

    text = '\n'.join(out)
    # 断词：trailing hyphen + newline + lowercase  → 合起来
    text = re.sub(r'(\w)-\n(\w)', r'\1\2', text)
    # 段落内换行合并：非空行且不以句末标点结尾 → 接上一行
    lines = text.split('\n')
    merged: list[str] = []
    for ln in lines:
        s = ln.strip()
        if not s:
            merged.append('')
            continue
        if merged and merged[-1] and not merged[-1].endswith(('.', ':', '?', '!', '"', '”')):
            merged[-1] = merged[-1] + ' ' + s
        else:
            merged.append(s)
    text = '\n'.join(merged)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def chunk_text(text: str, size: int) -> list[str]:
    """按段落切成不超过 size 字符的块。"""
    paras = text.split('\n\n')
    chunks, cur = [], ''
    for p in paras:
        p = p.strip()
        if not p:
            continue
        if len(cur) + len(p) + 2 > size and cur:
            chunks.append(cur.strip())
            cur = p
        else:
            cur = (cur + '\n\n' + p) if cur else p
    if cur.strip():
        chunks.append(cur.strip())
    return chunks


# ---------------------------------------------------------------- 调用模型

def call_api(text: str, retries: int = 5) -> str:
    if not API_KEY:
        sys.exit('未设置 TR_API_KEY。先 export TR_API_KEY=... 再跑。')

    body = json.dumps({
        'model': MODEL,
        'temperature': TEMPERATURE,
        'messages': [
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {'role': 'user', 'content': text},
        ],
    }).encode()

    last = None
    for i in range(retries):
        req = urllib.request.Request(
            f'{BASE_URL}/chat/completions', data=body,
            headers={'Content-Type': 'application/json',
                     'Authorization': f'Bearer {API_KEY}'})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                data = json.loads(r.read())
            return data['choices'][0]['message']['content'].strip()
        except urllib.error.HTTPError as e:
            detail = e.read()[:300].decode('utf-8', 'ignore')
            last = f'HTTP {e.code}: {detail}'
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(2 * (i + 1))
                continue
            raise RuntimeError(last)
        except Exception as e:                      # noqa: BLE001
            last = str(e)
            time.sleep(2 * (i + 1))
    raise RuntimeError(f'多次重试仍失败：{last}')


def cached_translate(chunk: str) -> str:
    os.makedirs(CACHE_DIR, exist_ok=True)
    key = hashlib.sha256((MODEL + '\x00' + chunk).encode()).hexdigest()[:32]
    path = os.path.join(CACHE_DIR, key + '.txt')
    if os.path.exists(path):
        return open(path, encoding='utf-8').read()
    zh = call_api(chunk)
    open(path, 'w', encoding='utf-8').write(zh)
    return zh


# ---------------------------------------------------------------- 主流程

def do_chapter(pdf: str, ch: int, rng: tuple[int, int], dump_only: bool,
               out_dir: str) -> None:
    start, end = rng
    pages = [page_text(pdf, p) for p in range(start, end + 1)]
    text = clean_pages(pages)

    if dump_only:
        os.makedirs(out_dir, exist_ok=True)
        p = os.path.join(out_dir, f'ch{ch:02d}_source.txt')
        open(p, 'w', encoding='utf-8').write(text)
        print(f'  原文已抽出 → {p}（{len(text)} 字符）')
        return

    chunks = chunk_text(text, CHUNK_CHARS)
    print(f'  第 {ch} 章：PDF p{start}–{end}，{len(text)} 字符，切 {len(chunks)} 段')

    parts = []
    for i, c in enumerate(chunks, 1):
        print(f'    段 {i}/{len(chunks)} …', end='', flush=True)
        parts.append(cached_translate(c))
        print(' ok')

    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, f'ch{ch:02d}.md')
    with open(dst, 'w', encoding='utf-8') as f:
        f.write(f'# 第 {ch} 章\n\n> 译自原书 PDF 第 {start}–{end} 页（自动翻译，未人工校对）\n\n---\n\n')
        f.write('\n\n'.join(parts))
        f.write('\n')
    print(f'  → {dst}')


def estimate(pdf: str, ranges: dict[int, tuple[int, int]], chs: list[int]) -> None:
    total_chars = 0
    for ch in chs:
        s, e = ranges[ch]
        total_chars += sum(len(page_text(pdf, p)) for p in range(s, e + 1))
    # 英文约 0.25 token/字符；中文输出约 1 token/汉字，按 0.6 折算
    tin = total_chars / 4
    tout = total_chars * 0.6
    print(f'选定 {len(chs)} 章，原文 {total_chars:,} 字符')
    print(f'  输入约 {tin:,.0f} tokens，输出约 {tout:,.0f} tokens')
    n_chunks = max(1, total_chars // max(1, CHUNK_CHARS))
    print(f'  大致分 {n_chunks} 段请求')
    print('  实际费用取决于你的模型单价，这里只给量级。')


def main() -> None:
    ap = argparse.ArgumentParser(description='把 PDF 书按章翻译成中文 Markdown')
    ap.add_argument('--pdf', required=True)
    ap.add_argument('--chapter', type=int)
    ap.add_argument('--chapters', help='形如 1-14 或 1,3,5')
    ap.add_argument('--out', default='book_zh')
    ap.add_argument('--estimate', action='store_true')
    ap.add_argument('--dump-text', action='store_true', help='只抽原文，不翻译')
    ap.add_argument('--list-chapters', action='store_true')
    a = ap.parse_args()

    total = pdf_pages(a.pdf)
    ranges = find_chapters(a.pdf, total)
    if not ranges:
        sys.exit('没扫到 CHAPTER 页眉，可能这本 PDF 的章节标记不同')

    if a.list_chapters:
        for ch, (s, e) in sorted(ranges.items()):
            print(f'  第 {ch:2d} 章  PDF p{s}–{e}')
        return

    if a.chapter:
        chs = [a.chapter]
    elif a.chapters:
        chs = []
        for part in a.chapters.split(','):
            if '-' in part:
                lo, hi = part.split('-')
                chs.extend(range(int(lo), int(hi) + 1))
            else:
                chs.append(int(part))
    else:
        sys.exit('指定 --chapter / --chapters，或先 --list-chapters 看看')

    chs = [c for c in chs if c in ranges]
    if not chs:
        sys.exit('指定的章不在 PDF 里')

    if a.estimate:
        estimate(a.pdf, ranges, chs)
        return

    for ch in chs:
        do_chapter(a.pdf, ch, ranges[ch], a.dump_text, a.out)


if __name__ == '__main__':
    main()
