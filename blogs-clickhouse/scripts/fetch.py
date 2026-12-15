#!/usr/bin/env python3
"""抓取 ClickHouse 博客的英文原文到 .staging/。

为什么只有博客
--------------
ClickHouse 官方**文档**有完整中文版（`clickhouse.com/docs/zh/...`），
翻译它属于重复劳动，所以本站只处理博客。

博客的 `/zh/blog/` **不是中文版**——它只是中文页面外壳，正文仍是英文
（实测汉字数为 0）。所以博客需要翻译。

正文来源
--------
`sitemap.xml` 枚举 `clickhouse.com/blog/<slug>`，正文取 `<url>.md`。

两者都直接拿 Markdown（比 HTML 干净得多：博客 33KB vs 414KB），省掉
HTML→Markdown 的清洗步骤。文件命名：

    blogs-clickhouse/.staging/blog-<NNNN>-<slug>.md     # 4 位编号
    blogs-clickhouse/docs/<section>/<NNN>-<slug>.md     # 3 位编号，按 section 分目录

用法
----
    python3 blogs-clickhouse/scripts/fetch.py --enumerate        # 刷新索引
    python3 blogs-clickhouse/scripts/fetch.py --stage            # 抓全部未抓的
    python3 blogs-clickhouse/scripts/fetch.py --stage --kind blog --limit 20
    python3 blogs-clickhouse/scripts/fetch.py --status
"""
import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://clickhouse.com"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
MANIFEST = os.path.join(ROOT, "_manifest.json")
STAGING = os.path.join(ROOT, ".staging")
DOCS = os.path.join(STAGING, "docs")




def get(url, timeout=45, retries=5):
    """带指数退避的 GET。

    clickhouse.com 在并发稍高时会返回瞬时 404/429（并非真的不存在），
    所以所有异常都重试，而不是只重试网络错误。
    """
    import time
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "ignore")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.2 * (i + 1))
    raise last


# ---------------------------------------------------------------- 枚举

def crawl_docs():
    seen, pages, q = set(), set(), [f"{BASE}/docs/llms.txt"]
    seen.add(q[0])
    while q:
        url = q.pop(0)
        try:
            txt = get(url)
        except Exception as e:  # noqa: BLE001
            print(f"  [WARN] shard {url}: {e}")
            continue
        for m in RE_MD.findall(txt):
            if lang_of(m) in LANGS:
                continue
            pages.add(m[:-3] if m.endswith(".md") else m)
        for sh in RE_SHARD.findall(txt):
            if sh not in seen:
                seen.add(sh)
                q.append(sh)
    return sorted(pages)


def crawl_blog():
    sm = get(f"{BASE}/sitemap.xml", timeout=90)
    urls = set(re.findall(r"<loc>([^<]+)</loc>", sm))
    out = set()
    for u in urls:
        u = u.rstrip("/")
        if re.search(r"/blog/[^/]+$", u) and not u.endswith("/blog"):
            out.add(u)
    return sorted(out)


def slug_of(url):
    return url.rstrip("/").rsplit("/", 1)[-1][:80]


def doc_section(url):
    """文档按一级栏目分目录：/docs/<a>/<b>/... → <a>。"""
    u = url[:-3] if url.endswith(".md") else url
    m = re.match(r"https://clickhouse\.com/docs/([^/]+)/", u)
    return m.group(1) if m else "_root"


def enumerate_all():
    print("== 枚举博客 ==")
    blog = crawl_blog()
    print(f"  {len(blog)} 篇")
    print("== 枚举文档 ==")
    docs = crawl_docs()
    print(f"  {len(docs)} 页（去重后）")

    items = []
    for i, u in enumerate(blog, 1):
        items.append({
            "kind": "blog", "url": u, "no": i,
            "filename": f"blog-{i:04d}-{slug_of(u)}.md",
            "section": "blog",
        })
    # 文档按 section 分组后各自编号
    by_sec = {}
    for u in docs:
        by_sec.setdefault(doc_section(u), []).append(u)
    for sec in sorted(by_sec):
        for i, u in enumerate(sorted(by_sec[sec]), 1):
            items.append({
                "kind": "doc", "url": u, "no": i, "section": sec,
                "filename": f"{i:03d}-{slug_of(u)}.md",
            })

    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump({"site": "clickhouse", "articles": items}, f,
                  ensure_ascii=False, indent=1)
    print(f"\n写出 {len(items)} 条 -> {MANIFEST}")
    return items


def load_manifest():
    if not os.path.exists(MANIFEST):
        return []
    with open(MANIFEST, encoding="utf-8") as f:
        return json.load(f).get("articles", [])


# ---------------------------------------------------------------- 抓正文

def stage_one(item):
    kind = item["kind"]
    if kind == "blog":
        out = os.path.join(STAGING, item["filename"])
    else:
        out = os.path.join(DOCS, item["section"], item["filename"])
    if os.path.exists(out) and os.path.getsize(out) > 200:
        return ("skip", out)

    base = item["url"].rstrip("/")
    url = base if base.endswith(".md") else base + ".md"
    try:
        md = get(url)
    except Exception as e:  # noqa: BLE001
        return ("fail", f"{item['url']}: {e}")

    if len(md) < 200:
        return ("fail", f"{item['url']}: 正文过短({len(md)}B)")

    md = clean_markdown(md)

    if kind == "blog":
        title, date, author = parse_blog_frontmatter(md)
        body = strip_frontmatter(md)
    else:
        title, date, author = parse_doc_header(md)
        body = strip_doc_banner(md)

    header = (
        f"> 原文标题：{title}\n"
        f"> 原文链接：{item['url']}\n"
        f"> 发布日期：{date}\n"
    )
    if author:
        header += f"> 原文作者：{author}\n"
    header += f"> 分类：{'博客' if kind == 'blog' else '文档'}\n"
    header += f"> 编号：{item['no']}\n\n---\n\n"

    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(header + body)
    return ("ok", out)


RE_FM = re.compile(r"^---\n(.*?)\n---\n", re.S)


def parse_blog_frontmatter(md):
    """博客 md 自带 YAML frontmatter，取标题/日期/作者。"""
    m = RE_FM.match(md)
    title = date = author = ""
    if m:
        fm = m.group(1)
        t = re.search(r'^title:\s*"?([^"\n]+)"?', fm, re.M)
        d = re.search(r'^date:\s*"?([0-9]{4}-[0-9]{2}-[0-9]{2})', fm, re.M)
        a = re.search(r'^author:\s*"?([^"\n]+)"?', fm, re.M)
        title = t.group(1).strip() if t else ""
        date = d.group(1) if d else ""
        author = a.group(1).strip() if a else ""
    if not title:                      # 退化：取第一个 H1
        h = re.search(r"^#\s+(.+)$", md, re.M)
        title = h.group(1).strip() if h else ""
    return title, date or "文中未注明", author


def strip_frontmatter(md):
    return RE_FM.sub("", md, count=1).lstrip("\n")


def parse_doc_header(md):
    """文档 md 没有 frontmatter：H1 是标题，紧随的 `> 摘要` 是描述。"""
    h = re.search(r"^#\s+(.+)$", md, re.M)
    return (h.group(1).strip() if h else ""), "文中未注明", ""


def strip_doc_banner(md):
    """去掉 llms.txt 的引导横幅（前 3 行 blockquote）。"""
    lines = md.split("\n")
    i = 0
    while i < len(lines) and (lines[i].startswith(">") or not lines[i].strip()):
        i += 1
    return "\n".join(lines[i:])


def clean_markdown(md):
    """统一换行、去掉行尾空白。"""
    md = md.replace("\r\n", "\n")
    return "\n".join(l.rstrip() for l in md.split("\n"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--enumerate", action="store_true")
    ap.add_argument("--stage", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--kind", choices=["blog", "doc"])
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()

    if a.enumerate:
        enumerate_all()
        return 0

    items = load_manifest()
    if not items:
        print("无 manifest，请先 --enumerate")
        return 1
    if a.kind:
        items = [x for x in items if x["kind"] == a.kind]

    if a.status:
        ok = sum(1 for x in items if os.path.exists(
            os.path.join(STAGING, x["filename"]) if x["kind"] == "blog"
            else os.path.join(DOCS, x["section"], x["filename"])))
        print(f"共 {len(items)} 条，已暂存 {ok}，待抓 {len(items) - ok}")
        return 0

    if a.stage:
        todo = [x for x in items if not os.path.exists(
            os.path.join(STAGING, x["filename"]) if x["kind"] == "blog"
            else os.path.join(DOCS, x["section"], x["filename"]))]
        if a.limit:
            todo = todo[:a.limit]
        print(f"待抓 {len(todo)} 条，并发 {a.workers}")
        nok = nfail = nskip = 0
        with ThreadPoolExecutor(max_workers=a.workers) as ex:
            for i, (st, msg) in enumerate(ex.map(stage_one, todo), 1):
                if st == "ok":
                    nok += 1
                elif st == "fail":
                    nfail += 1
                    if nfail <= 10:
                        print(f"  [FAIL] {msg}")
                else:
                    nskip += 1
                if i % 50 == 0:
                    print(f"  {i}/{len(todo)}  成功 {nok} 失败 {nfail}")
        print(f"完成：成功 {nok}，失败 {nfail}，跳过 {nskip}")
        return 0 if nfail == 0 else 2

    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
