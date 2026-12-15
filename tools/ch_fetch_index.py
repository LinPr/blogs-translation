#!/usr/bin/env python3
"""抓取 ClickHouse 的 llms.txt 文档树，得到全部页面清单。

llms.txt 的结构是「分片指向分片」：
    docs/llms.txt
      → docs/_llms/en/databases.txt   (1821 pages)
        → docs/_llms/en/databases/reference.txt  (1389 pages)
          → ...（继续嵌套）

同一个页面会在多个分片里重复出现，所以最后要按 URL 去重。
只保留英文（`/docs/ar/`、`/docs/ja/` 等其它语言前缀要排除）。

用法：
    python3 tools/ch_fetch_index.py --docs   --out .work/ch-docs.json
    python3 tools/ch_fetch_index.py --blog   --out .work/ch-blog.json
"""
import argparse
import json
import re
import urllib.request
from collections import deque

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
BASE = "https://clickhouse.com"
DOCS_ROOT = f"{BASE}/docs/llms.txt"
RE_MD = re.compile(r"https://clickhouse\.com/docs/[^\s)]+\.md")
RE_SHARD = re.compile(r"https://clickhouse\.com/docs/_llms/[^\s)]+\.txt")
# 非英文语言前缀：/docs/<lang>/...
LANGS = {"ar", "cs", "es", "fr", "ja", "ko", "pt", "ru", "tr", "zh", "de", "it"}


def get(url, timeout=40, retries=4):
    """带重试的 GET：本机到 clickhouse.com 偶发 DNS 抖动。"""
    import time
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "ignore")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (i + 1))
    raise last


def lang_of(url):
    """取 /docs/<seg>/ 的 <seg>，小写并按 '-' 截出基础语言码。

    ClickHouse 的语言目录既有 `pt`、`ja`，也有 `pt-BR`、`pt-br` 这种，
    只比对整段会漏掉地区变体（实测漏了 2966 页葡萄牙语）。
    """
    m = re.match(r"https://clickhouse\.com/docs/([^/]+)/", url)
    if not m:
        return ""
    return m.group(1).lower().split("-")[0]


def is_english_doc(url):
    return lang_of(url) not in LANGS


def crawl_docs():
    """广度优先展开分片，返回去重后的英文页面 URL 列表。"""
    seen_shards = set()
    pages = set()
    q = deque([DOCS_ROOT])
    seen_shards.add(DOCS_ROOT)

    while q:
        url = q.popleft()
        try:
            txt = get(url)
        except Exception as e:  # noqa: BLE001
            print(f"  [WARN] {url}: {e}")
            continue

        for m in RE_MD.findall(txt):
            if is_english_doc(m):
                pages.add(m[:-3] if m.endswith(".md") else m)

        for sh in RE_SHARD.findall(txt):
            if sh not in seen_shards:
                seen_shards.add(sh)
                q.append(sh)

        if len(seen_shards) % 20 == 0:
            print(f"  已展开 {len(seen_shards)} 个分片，累计 {len(pages)} 页")

    print(f"  分片 {len(seen_shards)} 个，英文页面 {len(pages)} 个")
    return sorted(pages)


def crawl_blog():
    """从 sitemap 取博客文章（去掉 .md 后缀的纯净 URL）。"""
    sm = get(f"{BASE}/sitemap.xml", timeout=60)
    urls = set(re.findall(r"<loc>([^<]+)</loc>", sm))
    blog = set()
    for u in urls:
        u = u.rstrip("/")
        if re.search(r"/blog/[^/]+$", u) and not u.endswith("/blog"):
            blog.add(u)
    print(f"  sitemap 共 blog 文章 {len(blog)} 篇")
    return sorted(blog)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", action="store_true")
    ap.add_argument("--blog", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    items = []
    if a.docs:
        print("== 抓取文档索引 ==")
        for u in crawl_docs():
            items.append({"url": u, "kind": "doc"})
    if a.blog:
        print("== 抓取博客索引 ==")
        for u in crawl_blog():
            items.append({"url": u, "kind": "blog"})

    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    print(f"\n写出 {len(items)} 条 -> {a.out}")


if __name__ == "__main__":
    main()
