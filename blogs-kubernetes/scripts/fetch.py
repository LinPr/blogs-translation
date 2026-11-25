#!/usr/bin/env python3
"""
Kubernetes 博客抓取脚本

用法：
  python3 scripts/fetch.py --enumerate
  python3 scripts/fetch.py --stage [--year YYYY] [--limit N]
  python3 scripts/fetch.py --status

站点特征：
- URL 形式 https://kubernetes.io/blog/YYYY/MM/DD/<slug>/，**日期在路径里**
- 全量清单来自 https://kubernetes.io/en/sitemap.xml（约 1440 条带日期 URL）
- 正文容器：main 里的 div 内容（见 CONTENT_SELECTORS）
- 发布日期直接取 URL 里的 YYYY-MM-DD，无需抓页面
"""
import argparse
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from bs4 import BeautifulSoup
from markdownify import markdownify as to_md

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, '_manifest.json')
STAGING = os.path.join(ROOT, '.staging')
SITEMAP = 'https://kubernetes.io/en/sitemap.xml'

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
                  '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
}

CONTENT_SELECTORS = [
    'main div.col-lg-8',
    'main article',
    'div.post-content',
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
                r.encoding = 'utf-8'
                return r.text
            last = f'HTTP {r.status_code}'
        except Exception as e:  # noqa: BLE001
            last = str(e)
        time.sleep(1 + i * 2)
    raise RuntimeError(f'{url}: {last}')


def enumerate_():
    xml = fetch(SITEMAP)
    # sitemap 里 <loc> 是主 URL；alternate hreflang 用 href
    urls = re.findall(r'<loc>(https://kubernetes\.io/blog/[^<]+)</loc>', xml)
    urls = sorted(set(u if u.endswith('/') else u + '/' for u in urls))
    arts = []
    used_names = {}
    for u in urls:
        # 两种路径形态：
        #   /blog/YYYY/MM/DD/slug/  （新）
        #   /blog/YYYY/MM/slug/     （老，无日）
        m = re.match(r'https://kubernetes\.io/blog/(\d{4})/(\d{2})/(\d{2})/(.+?)/?$', u)
        if m:
            y, mo, dd, slug = m.groups()
            date = f'{y}-{mo}-{dd}'
        else:
            m = re.match(r'https://kubernetes\.io/blog/(\d{4})/(\d{2})/(.+?)/?$', u)
            if not m:
                continue
            y, mo, slug = m.groups()
            date = f'{y}-{mo}-00'      # 无日，写 00 占位，排序仍在月内靠前
        # slug 里可能还带 /（如 .../ssl/tls-termination-in-...），压平成 -
        slug = slug.replace('/', '-')
        arts.append({'title': '', 'url': u, 'slug': slug, 'date': date, 'year': y})
    arts.sort(key=lambda a: (a['date'], a['slug']))
    for i, a in enumerate(arts, 1):
        a['no'] = i
        name = f'{i:03d}-{a["slug"]}.md'
        if name in used_names:
            name = f'{i:03d}-{a["slug"]}-{i}.md'
        used_names[name] = 1
        a['filename'] = name
    json.dump({'site': 'kubernetes', 'articles': arts},
              open(MANIFEST, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f'已写入 {MANIFEST}（{len(arts)} 条）')
    by = {}
    for a in arts:
        by[a['year']] = by.get(a['year'], 0) + 1
    print('按年份:', dict(sorted(by.items())))
    nod = [a['slug'] for a in arts if a['date'].endswith('-00')]
    print(f'无日（月级日期占位 00）{len(nod)} 篇')


def parse_article(html):
    soup = BeautifulSoup(html, 'lxml')
    title = ''
    h1 = soup.find('h1')
    if h1:
        title = h1.get_text(' ', strip=True)
    if not title:
        og = soup.find('meta', property='og:title')
        title = og['content'].strip() if og and og.get('content') else ''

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
        el = soup.find('main') or soup.find('article')

    if el is not None:
        for junk in el.select('script, style, noscript, nav, form, svg, '
                              '[class*=share], [class*=newsletter], '
                              '[class*=related], [class*=sidebar], '
                              '[class*=comment], footer'):
            junk.decompose()
    body = to_md(str(el), heading_style='ATX', bullets='-') if el else ''
    return title, clean_body(body)


def clean_body(md):
    md = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', md)
    md = re.sub(r'\[([^\]]*)\]\(#\)', r'\1', md)
    for marker in ('\nSign up for', '\nSubscribe to', '\nRelated content',
                   '\nShare this', '\n_This post was'):
        i = md.find(marker)
        if i > 200:
            md = md[:i]
    md = re.sub(r'\n{3,}', '\n\n', md)
    return md.strip()


def stage(limit=None, year=None):
    man = json.load(open(MANIFEST, encoding='utf-8'))
    arts = man['articles']
    if year:
        arts = [a for a in arts if a['year'] == year]
    if limit:
        arts = arts[:limit]
    os.makedirs(STAGING, exist_ok=True)
    todo = [a for a in arts if not os.path.exists(os.path.join(STAGING, a['filename']))]
    print(f'待抓取 {len(todo)} 篇（共 {len(arts)}）')

    def work(a):
        try:
            html = fetch(a['url'])
            title, body = parse_article(html)
            if not body or len(body) < 200:
                return (a, f'EMPTY {len(body)}')
            head = [f'# {title or a["slug"]}', '',
                    f'> 原文标题：{title or a["slug"]}',
                    f'> 原文链接：{a["url"]}',
                    f'> 发布日期：{a["date"]}',
                    '', '---', '', body, '']
            open(os.path.join(STAGING, a['filename']), 'w',
                 encoding='utf-8').write('\n'.join(head))
            return (a, len(body))
        except Exception as e:  # noqa: BLE001
            return (a, f'ERR {e}')

    ok = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for i, (a, res) in enumerate(ex.map(work, todo), 1):
            if isinstance(res, int):
                ok += 1
            else:
                print('  ', res, a['filename'])
            if i % 50 == 0:
                print(f'  {i}/{len(todo)}')
    print(f'完成 {ok}/{len(todo)} -> {STAGING}')


def status():
    man = json.load(open(MANIFEST, encoding='utf-8'))
    arts = man['articles']
    staged = len(os.listdir(STAGING)) if os.path.isdir(STAGING) else 0
    done = sum(1 for a in arts
               if os.path.exists(os.path.join(ROOT, a['year'], a['filename'])))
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
