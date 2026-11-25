#!/usr/bin/env python3
"""
Grafana 博客抓取脚本

用法：
  python3 scripts/fetch.py --enumerate        # 分页枚举全部文章 + 日期 -> _manifest.json
  python3 scripts/fetch.py --stage            # 抓正文到 .staging/
  python3 scripts/fetch.py --stage --year 2025
  python3 scripts/fetch.py --status

站点特征（重要）：
- URL 形式 https://grafana.com/blog/<slug>/，**不含日期**
- 老文章（2023 之前）走无日期形式；新文章才有 /blog/YYYY/MM/DD/slug/
- 列表页 https://grafana.com/blog/?page=N 每页内嵌 JSON-LD `blogPosts[]`，
  含 url + datePublished + headline，可批量提取，比逐篇抓快得多
- 正文容器：article 内的富文本块（见 CONTENT_SELECTORS）
"""
import argparse
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from bs4 import BeautifulSoup
from markdownify import markdownify as to_md

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, '_manifest.json')
STAGING = os.path.join(ROOT, '.staging')
BASE = 'https://grafana.com'

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
                  '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
}

# 正文容器的候选选择器（按优先级）
# 注意：Grafana 的 div.rich-text 不在 <article> 内，所以根选择器不能带 article 前缀
CONTENT_SELECTORS = [
    'div.rich-text',
    '[class*="rich-text"]',
    'article div.rich-text',
    'article [class*="article-content"]',
    'article [class*="post-content"]',
    '[class*="article-body"]',
    'article',
    'main',
]


def session():
    s = requests.Session()
    s.headers.update(HEADERS)
    return s


def fetch(url, retries=2):
    s = session()
    last = None
    for i in range(retries + 1):
        try:
            r = s.get(url, timeout=60)
            if r.status_code == 200:
                r.encoding = r.encoding or 'utf-8'
                return r.text
            last = f'HTTP {r.status_code}'
        except Exception as e:  # noqa: BLE001
            last = str(e)
        time.sleep(1 + i * 2)
    raise RuntimeError(f'{url}: {last}')


# ---------------------------------------------------------------- enumerate
def listing_page(page):
    """返回 (posts, max_page)；posts 为该页内嵌的 blogPosts [{url, title, date}]"""
    url = f'{BASE}/blog/?pg=blog&page={page}'
    html = fetch(url)
    nums = [int(x) for x in re.findall(r'[?&]page=(\d+)', html)]
    max_page = max(nums) if nums else 0
    out = []
    # JSON-LD 里 url 少了斜杠：https://grafana.comblog/xxx
    for m in re.finditer(
            r'"url":"(https://grafana\.com/?blog/[^"]+)"\s*,\s*'
            r'"headline":"((?:[^"\\]|\\.)*)"[^}]*?'
            r'"datePublished":"([\d-]+)', html):
        u, title, date = m.group(1), m.group(2), m.group(3)
        u = u.replace('grafana.comblog/', 'grafana.com/blog/')
        u = re.sub(r'^http://', 'https://', u)
        if not u.endswith('/'):
            u += '/'
        try:
            title = json.loads('"' + title + '"')
        except Exception:  # noqa: BLE001
            pass
        out.append({'url': u, 'title': title, 'date': date[:10]})

    # 兜底：换一种顺序的 JSON（datePublished 在前）
    if not out:
        for m in re.finditer(
                r'"datePublished":"([\d-]+)"[^}]*?"url":"'
                r'(https://grafana\.com/?blog/[^"]+)"', html):
            date, u = m.group(1), m.group(2)
            u = u.replace('grafana.comblog/', 'grafana.com/blog/')
            if not u.endswith('/'):
                u += '/'
            out.append({'url': u, 'title': '', 'date': date[:10]})
    return out, max_page


def enumerate_():
    # 先抓第 1 页，拿到总页数（页码出现在 html 里）
    first, max_page = listing_page(1)
    if not max_page:
        max_page = 120
    print(f'共 {max_page} 页，每页约 20 条 -> 约 {max_page * 20} 篇')

    seen = {}

    def add(rows):
        n = 0
        for r in rows:
            if r['url'] not in seen:
                seen[r['url']] = r
                n += 1
        return n

    add(first)

    def work(p):
        try:
            rows, _ = listing_page(p)
            return p, rows
        except Exception as e:  # noqa: BLE001
            return p, e

    done = 1
    with ThreadPoolExecutor(max_workers=6) as ex:
        for p, rows in ex.map(work, range(2, max_page + 1)):
            done += 1
            if isinstance(rows, Exception):
                print(f'  page {p} 失败: {rows}')
            else:
                add(rows)
            if done % 20 == 0:
                print(f'  进度 {done}/{max_page}，累计 {len(seen)} 条')

    arts = []
    for u, r in seen.items():
        slug = u.rstrip('/').split('/')[-1]
        arts.append({'title': r['title'], 'url': u, 'slug': slug, 'date': r['date']})

    arts.sort(key=lambda a: (a['date'] or '9999', a['slug']))
    for i, a in enumerate(arts, 1):
        a['no'] = i
        a['filename'] = f'{i:03d}-{a["slug"]}.md'

    json.dump({'site': 'grafana', 'articles': arts},
              open(MANIFEST, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f'\n已写入 {MANIFEST}（{len(arts)} 条）')
    nod = [a['slug'] for a in arts if not a['date']]
    if nod:
        print(f'⚠ 无日期 {len(nod)} 篇，前 10 个: {nod[:10]}')
    by = {}
    for a in arts:
        by[a['date'][:4]] = by.get(a['date'][:4], 0) + 1
    print('按年份:', dict(sorted(by.items())))


# ------------------------------------------------------------------- stage
def parse_article(html):
    soup = BeautifulSoup(html, 'lxml')

    title = ''
    h1 = soup.find('h1')
    if h1:
        title = h1.get_text(' ', strip=True)
    if not title:
        og = soup.find('meta', property='og:title')
        title = og['content'].strip() if og and og.get('content') else ''

    date = ''
    m = soup.find('meta', property='article:published_time')
    if m and m.get('content'):
        date = m['content'][:10]
    if not date:
        m = re.search(r'"datePublished"\s*:\s*"([\d-]+)', html)
        if m:
            date = m.group(1)[:10]

    # 正文：页面上可能有多个 rich-text 块（如 up-next 推荐位也是 rich-text），
    # 取文本最长的那一个
    el = None
    for sel in CONTENT_SELECTORS:
        cands = soup.select(sel)
        if not cands:
            continue
        best = max(cands, key=lambda e: len(e.get_text()))
        if len(best.get_text()) > 400:
            el = best
            break
    if el is None:
        el = soup.find('article') or soup.find('main')

    if el is not None:
        for junk in el.select('script, style, noscript, nav, form, '
                              'svg, [class*=share], [class*=newsletter], '
                              '[class*=related], [class*=sidebar], '
                              '[class*=author-bio], [class*=comment]'):
            junk.decompose()

    body = to_md(str(el), heading_style='ATX', bullets='-') if el else ''
    return title, date, clean_body(body)


def clean_body(md):
    md = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', md)             # 装饰图去掉
    md = re.sub(r'\[([^\]]*)\]\(#\)', r'\1', md)             # 空锚点
    # 截掉常见的尾部模板块
    for marker in ('\nSign up for', '\nSubscribe to', '\nRelated content',
                   '\n**Related**', '\nShare this', '\n_This post was'):
        i = md.find(marker)
        if i > 200:
            md = md[:i]
    md = re.sub(r'\n{3,}', '\n\n', md)
    return md.strip()


def stage(limit=None, year=None):
    man = json.load(open(MANIFEST, encoding='utf-8'))
    arts = man['articles']
    if year:
        arts = [a for a in arts if a['date'].startswith(year)]
    if limit:
        arts = arts[:limit]
    os.makedirs(STAGING, exist_ok=True)
    todo = [a for a in reversed(arts) if not os.path.exists(os.path.join(STAGING, a["filename"]))]
    print(f'待抓取 {len(todo)} 篇（共 {len(arts)}）')

    def work(a):
        try:
            html = fetch(a['url'])
            title, date, body = parse_article(html)
            if not body or len(body) < 200:
                return (a, f'EMPTY {len(body)}')
            head = [f'# {title or a["title"]}', '',
                    f'> 原文标题：{a["title"] or title}',
                    f'> 原文链接：{a["url"]}',
                    f'> 发布日期：{a["date"] or date or "文中未注明"}',
                    '', '---', '', body, '']
            open(os.path.join(STAGING, a['filename']), 'w',
                 encoding='utf-8').write('\n'.join(head))
            return (a, len(body))
        except Exception as e:  # noqa: BLE001
            return (a, f'ERR {e}')

    ok = 0
    with ThreadPoolExecutor(max_workers=12) as ex:
        for i, (a, res) in enumerate(ex.map(work, todo), 1):
            if isinstance(res, int):
                ok += 1
            else:
                print('  ', res, a['filename'])
            if i % 20 == 0:
                print(f'  {i}/{len(todo)}')
    print(f'完成 {ok}/{len(todo)} -> {STAGING}')


def status():
    if not os.path.exists(MANIFEST):
        print('请先 --enumerate')
        return
    man = json.load(open(MANIFEST, encoding='utf-8'))
    arts = man['articles']
    staged = len(os.listdir(STAGING)) if os.path.isdir(STAGING) else 0
    done = 0
    for a in arts:
        p = os.path.join(ROOT, a['date'][:4], a['filename'])
        if os.path.exists(p):
            done += 1
    print(f'总计 {len(arts)} | staging {staged} | 已翻译 {done} | 剩余 {len(arts)-done}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--enumerate', action='store_true')
    ap.add_argument('--stage', action='store_true')
    ap.add_argument('--year')
    ap.add_argument('--limit', type=int)
    ap.add_argument('--status', action='store_true')
    a = ap.parse_args()
    if a.enumerate:
        enumerate_()
    elif a.stage:
        stage(a.limit, a.year)
    elif a.status:
        status()
    else:
        ap.print_help()
