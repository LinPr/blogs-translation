#!/usr/bin/env python3
"""
VictoriaMetrics 博客抓取脚本

用法：
  python3 scripts/fetch.py --enumerate      # 枚举全部文章 URL + 发布日期，写入 _manifest.json
  python3 scripts/fetch.py --stage [N]      # 抓取正文到 .staging/ （可选只抓前 N 篇）
  python3 scripts/fetch.py --status         # 显示进度

设计说明：
- 站点没有 index.md / 全文 RSS，只能从 HTML 提取正文。
- 正文容器：article.ds-blog-post__content
- 发布日期来源：<meta property="article:published_time">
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
BASE = 'https://victoriametrics.com'
SITEMAP = 'https://victoriametrics.com/sitemap.xml'

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
                  '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept-Language': 'en-US,en;q=0.9',
}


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
                # 站点声明 UTF-8，但 aiohttp/CF 有时不带 charset，requests 会退化成 latin-1
                r.encoding = 'utf-8'
                return r.text
            last = f'HTTP {r.status_code}'
        except Exception as e:  # noqa: BLE001
            last = str(e)
        time.sleep(1 + i * 2)
    raise RuntimeError(f'{url}: {last}')


# ---------------------------------------------------------------- enumerate
def blog_urls():
    xml = fetch(SITEMAP)
    urls = set(re.findall(r'<loc>(https://victoriametrics\.com/blog/[^<]+)</loc>', xml))
    # 只保留文章页：/blog/<slug>/  (4 层 /)
    out = []
    for u in urls:
        u = u.rstrip('/') + '/'
        path = u[len(BASE):]
        if path.count('/') == 3 and path.startswith('/blog/'):
            out.append(u)
    return sorted(set(out))


def parse_article(html):
    """返回 (title, date, body_markdown, tags)"""
    soup = BeautifulSoup(html, 'lxml')

    h1 = soup.find('h1')
    title = h1.get_text(' ', strip=True) if h1 else ''

    if not title:
        og = soup.find('meta', property='og:title')
        title = og['content'].strip() if og and og.get('content') else ''

    date = ''
    m = soup.find('meta', property='article:published_time')
    if m and m.get('content'):
        date = m['content'][:10]
    if not date:
        m = soup.select_one('meta[data-pagefind-meta="date[content]"]')
        if m and m.get('content'):
            try:
                from datetime import datetime
                date = datetime.strptime(m['content'].strip(), '%b %d, %Y').strftime('%Y-%m-%d')
            except ValueError:
                pass

    el = soup.select_one('.ds-blog-post__content')
    if el is None:
        el = soup.select_one('[class*="blog-post__content"]')
    if el is None:
        el = soup.find('article')

    if el is not None:
        # 站点在每个标题后插入一个 <h2 class="hash">#</h2> 锚点，
        # markdownify 会把它变成 ``## #`` 噪声，先整体剔除。
        for junk in el.select('h1.hash, h2.hash, h3.hash, h4.hash, '
                              '[class*=anchor], [aria-label="Anchor"], '
                              'script, style, noscript'):
            junk.decompose()

    body = to_md(str(el), heading_style='ATX', bullets='-') if el else ''

    tags = []
    for a in soup.select('a[href^="/blog/tags/"]'):
        t = a.get_text(strip=True)
        if t and t not in tags:
            tags.append(t)

    return title, date, clean_body(body), tags


def clean_body(md):
    # 站点把标题包在 <a href="#anchor"> 里，markdownify 输出成：
    #     [## Introduction](#introduction)
    # 先还原成标准 ATX 标题。
    md = re.sub(r'^\[(#{1,6})[ \t]+(.+?)\]\(#[^)]*\)[ \t]*$', r'\1 \2', md, flags=re.M)
    # 兜底：其它形式的锚点残片
    md = re.sub(r'^#{1,6}[ \t]*#+\][^\n]*$\n?', '', md, flags=re.M)
    md = re.sub(r'^#{1,6}[ \t]+#+[ \t]*$\n?', '', md, flags=re.M)
    md = re.sub(r'\[#+\]\(#[^)]*\)', '', md)
    md = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', md)          # 图片去掉（多为装饰）
    # 去掉尾部 tags / 评论 / 分享等区块
    for marker in ('\n* [opentelemetry]', '\nLeave a comment below',
                   '\nPlease enable JavaScript to view the'):
        i = md.find(marker)
        if i > 0:
            md = md[:i]
    md = re.sub(r'\n{3,}', '\n\n', md)
    return md.strip()


def enumerate_():
    urls = blog_urls()
    print(f'发现 {len(urls)} 篇文章，开始抓取元数据……')
    rows = []

    def work(u):
        try:
            html = fetch(u)
            title, date, _body, tags = parse_article(html)
            slug = u[len(BASE):].strip('/').split('/')[-1]
            return {'title': title, 'url': u, 'slug': slug, 'date': date,
                    'tags': tags, 'parts': len(u[len(BASE):].strip('/').split('/'))}
        except Exception as e:  # noqa: BLE001
            print('FAIL', u, e)
            return None

    with ThreadPoolExecutor(max_workers=6) as ex:
        for i, row in enumerate(ex.map(work, urls), 1):
            if row:
                rows.append(row)
            if i % 25 == 0:
                print(f'  {i}/{len(urls)}')

    rows.sort(key=lambda r: (r['date'] or '9999', r['slug']))
    for i, r in enumerate(rows, 1):
        r['no'] = i
        r['filename'] = f'{i:03d}-{r["slug"]}.md'

    json.dump({'site': 'victoriametrics', 'articles': rows},
              open(MANIFEST, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f'已写入 {MANIFEST}（{len(rows)} 条）')
    nodate = [r['slug'] for r in rows if not r['date']]
    if nodate:
        print(f'⚠ 无日期 {len(nodate)} 篇: {nodate}')


# ------------------------------------------------------------------- stage
def stage(limit=None):
    man = json.load(open(MANIFEST, encoding='utf-8'))
    arts = man['articles'][:limit] if limit else man['articles']
    os.makedirs(STAGING, exist_ok=True)
    todo = [a for a in arts
            if not os.path.exists(os.path.join(STAGING, a['filename']))]
    print(f'待抓取 {len(todo)} 篇（共 {len(arts)}）')

    def work(a):
        try:
            html = fetch(a['url'])
            title, date, body, tags = parse_article(html)
            if not body or len(body) < 200:
                return (a, None)
            head = [f'# {title}', '',
                    f'> 原文标题：{title}',
                    f'> 原文链接：{a["url"]}',
                    f'> 发布日期：{date or "文中未注明"}',
                    '', '---', '', body, '']
            out = os.path.join(STAGING, a['filename'])
            open(out, 'w', encoding='utf-8').write('\n'.join(head))
            return (a, len(body))
        except Exception as e:  # noqa: BLE001
            return (a, f'ERR {e}')

    ok = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for i, (a, res) in enumerate(ex.map(work, todo), 1):
            if isinstance(res, int):
                ok += 1
            elif res is None:
                print('  EMPTY', a['slug'])
            else:
                print('  ', res, a['slug'])
            if i % 25 == 0:
                print(f'  {i}/{len(todo)}')
    print(f'完成 {ok}/{len(todo)}，输出目录 {STAGING}')


def status():
    if not os.path.exists(MANIFEST):
        print('尚无 _manifest.json，请先 --enumerate')
        return
    man = json.load(open(MANIFEST, encoding='utf-8'))
    arts = man['articles']
    have = len([f for f in os.listdir(STAGING)]) if os.path.isdir(STAGING) else 0
    done = 0
    for a in arts:
        for d in os.listdir(ROOT):
            p = os.path.join(ROOT, d, a['filename'])
            if d[:4].isdigit() and os.path.exists(p):
                done += 1
                break
    print(f'总计 {len(arts)} 篇 | 已抓取 staging {have} | 已翻译 {done}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--enumerate', action='store_true')
    ap.add_argument('--stage', nargs='?', const=0, type=int)
    ap.add_argument('--status', action='store_true')
    a = ap.parse_args()
    if a.enumerate:
        enumerate_()
    elif a.stage is not None:
        stage(a.stage or None)
    elif a.status:
        status()
    else:
        ap.print_help()
