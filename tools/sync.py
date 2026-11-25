#!/usr/bin/env python3
"""增量同步：访问官网，把还没翻译过的新文章拉下来。

这是「每次用户说『同步一下最新文章』」时的**唯一入口**。

## 为什么不能直接用 blogs-*/scripts/fetch.py --enumerate

`fetch.py --enumerate` 会**按官网当前顺序重新编号并覆写 `_manifest.json`**。
本仓库的译文文件名（`001-xxx.md`）是按历史编号固化的，官网一旦调整日期或
下架文章，重编号会让 manifest 与磁盘上的 1000+ 个文件名错位——2026-11-24
就因此把 cncf 的 1333 条对错了位，靠从译文头部反向重建才救回来。

所以这里的做法是 **merge，不 overwrite**：

1. 抓官网列表 → 拿到「官网现有文章集合」（url → title/date）
2. 读本地 `_manifest.json` → 已有条目**原样保留**（编号、filename 一个不动）
3. 只把「官网有、本地没有」的 URL 作为**新增**追加，编号接着最大值往后排
4. 把新增条目写进 manifest，并抓它们的正文到 `.staging/`
5. 输出待办池

## 用法

    python3 tools/sync.py --check              # 只报告有几个新文章（不写文件）
    python3 tools/sync.py                      # 同步：合并新增 + 抓正文 + 生成待办池
    python3 tools/sync.py --site grafana       # 只同步一个站点
    python3 tools/sync.py --no-stage           # 只更新 manifest，不抓正文

## 退出码

    0  正常（不管有没有新增）
    1  有站点抓取失败（新增可能不完整）
"""
import argparse
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES = ["otel", "grafana", "victoriametrics", "kubernetes", "cncf"]


# ---------------------------------------------------------------- manifest 读写

def manifest_path(site):
    return os.path.join(ROOT, f"blogs-{site}", "_manifest.json")


def load_raw(site):
    p = manifest_path(site)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def as_articles(raw):
    """统一成 [{title,url,slug,date,year,no,filename}]。"""
    if raw is None:
        return []
    if isinstance(raw, dict) and "articles" in raw:
        return list(raw["articles"])
    if isinstance(raw, dict):                      # otel：按年份分组
        out = []
        for year, items in raw.items():
            for a in items:
                a = dict(a)
                a.setdefault("year", year)
                a.setdefault("filename", f"{a.get('slug')}.md")
                out.append(a)
        return out
    return list(raw) if isinstance(raw, list) else []


def save_articles(site, arts, like_otel):
    p = manifest_path(site)
    if like_otel:                                  # 保持 otel 的按年份分组形状
        grouped = {}
        for a in arts:
            grouped.setdefault(str(a.get("year", "")), []).append(a)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(grouped, f, ensure_ascii=False, indent=1)
    else:
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"site": site, "articles": arts}, f,
                      ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- 官网枚举

def fetch_otel_listing():
    """otel 没有 fetch.py，直接抓首页 + RSS 合并出文章列表。

    首页能覆盖全部历史文章（287 篇）；RSS 只有最近 20 篇，
    但能兜住「首页分页没刷新」的极新文章，所以两边取并集。
    """
    import urllib.request

    def get(u):
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        return urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "ignore")

    found = {}
    try:
        h = get("https://opentelemetry.io/blog/")
        for m in re.finditer(r'href="?(/blog/(\d{4})/([^/"\s>]+)/?)', h):
            year, slug = m.group(2), m.group(3)
            found[(year, slug)] = ("https://opentelemetry.io/blog/%s/%s/" % (year, slug), "")
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] otel 首页抓取失败：{e}")

    try:
        x = get("https://opentelemetry.io/blog/index.xml")
        for m in re.finditer(r"<link>https://opentelemetry\.io/blog/(\d{4})/([^/<]+)/?</link>", x):
            year, slug = m.group(1), m.group(2)
            found.setdefault((year, slug),
                             ("https://opentelemetry.io/blog/%s/%s/" % (year, slug), ""))
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] otel RSS 抓取失败：{e}")

    if not found:
        return None
    return [(u, t, "") for (u, t) in found.values()]


def fetch_site_listing(site):
    """调该站 fetch.py 的枚举能力，拿官网现有文章列表。

    各站点脚本不同，这里用两种方式：
      - 有 `--enumerate-dry`（本仓库新增）→ 直接拿 JSON，不落盘
      - 否则跑 `--enumerate` 到临时副本目录，再读它写出的 manifest
    返回 [(url, title, date)]，失败返回 None。
    """
    base = os.path.join(ROOT, f"blogs-{site}")
    if not os.path.isdir(base):
        return None

    if site == "otel":
        return fetch_otel_listing()

    # 方式一：脚本支持 --json 输出（新加的能力）
    out = _try_json_listing(base)
    if out is not None:
        return out

    # 方式二：在临时目录里跑 --enumerate，避免污染真 manifest
    return _enumerate_in_tmp(site, base)


def _try_json_listing(base):
    fetch = os.path.join(base, "scripts", "fetch.py")
    if not os.path.exists(fetch):
        return None
    with open(fetch, encoding="utf-8") as f:
        src = f.read()
    if "--json" not in src:
        return None
    try:
        p = subprocess.run([sys.executable, "scripts/fetch.py", "--enumerate", "--json"],
                           cwd=base, capture_output=True, text=True, timeout=900)
        if p.returncode != 0:
            return None
        data = json.loads(p.stdout)
        return [(a.get("url", ""), a.get("title", ""), a.get("date", "")) for a in data]
    except Exception:  # noqa: BLE001
        return None


def _enumerate_in_tmp(site, base):
    """把 fetch.py + 现有 manifest 复制到临时目录跑枚举，读回它写的结果。

    fetch.py 的输出路径都是相对脚本所在目录的 `../_manifest.json`，
    所以在 tmp 下造一个同名结构即可拦截写入。
    """
    import shutil
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        fake = os.path.join(tmp, f"blogs-{site}")
        os.makedirs(os.path.join(fake, "scripts"), exist_ok=True)
        shutil.copy2(os.path.join(base, "scripts", "fetch.py"),
                     os.path.join(fake, "scripts", "fetch.py"))
        # 先放一份空 manifest，脚本通常会在其上追加/覆盖
        with open(os.path.join(fake, "_manifest.json"), "w", encoding="utf-8") as f:
            f.write('{"site":"%s","articles":[]}' % site)
        try:
            p = subprocess.run([sys.executable, "scripts/fetch.py", "--enumerate"],
                               cwd=fake, capture_output=True, text=True, timeout=1800)
        except subprocess.TimeoutExpired:
            return None
        if p.returncode != 0:
            print(f"    [FAIL] 枚举失败：{(p.stderr or '').strip().splitlines()[-1:]}")
            return None
        out = os.path.join(fake, "_manifest.json")
        if not os.path.exists(out):
            return None
        with open(out, encoding="utf-8") as f:
            raw = json.load(f)
        return [(a.get("url", ""), a.get("title", ""), a.get("date", ""))
                for a in as_articles(raw)]


# ---------------------------------------------------------------- 状态

def translated_files(site):
    d = os.path.join(ROOT, f"blogs-{site}")
    out = set()
    for y in (os.listdir(d) if os.path.isdir(d) else []):
        yd = os.path.join(d, y)
        if y.isdigit() and os.path.isdir(yd):
            out |= {f for f in os.listdir(yd) if f.endswith(".md")}
    return out


def staged_files(site):
    d = os.path.join(ROOT, f"blogs-{site}", ".staging")
    return {f for f in os.listdir(d) if f.endswith(".md")} if os.path.isdir(d) else set()


def pending(site):
    """有原文但没译文。"""
    d = os.path.join(ROOT, f"blogs-{site}")
    arts = as_articles(load_raw(site))
    staged = staged_files(site)
    out = []
    for a in arts:
        fn = a.get("filename")
        if not fn or fn not in staged:
            continue
        year = str(a.get("year") or (a.get("date") or "")[:4])
        if os.path.exists(os.path.join(d, year, fn)):
            continue
        out.append({
            "src": f"blogs-{site}/.staging/{fn}",
            "dst": f"blogs-{site}/{year}/{fn}",
            "url": a.get("url", ""),
            "title": a.get("title", ""),
            "date": a.get("date", ""),
            "year": year,
            "slug": fn[:-3],
        })
    out.sort(key=lambda x: (x.get("date", ""), x["dst"]))
    return out


def missing_source(site):
    """manifest 里有、但 .staging 没原文的（需要抓）。"""
    arts = as_articles(load_raw(site))
    staged = staged_files(site)
    trans = translated_files(site)
    out = []
    for a in arts:
        fn = a.get("filename")
        if not fn or fn in staged or fn in trans:
            continue
        out.append(a)
    return out


def slug_of(url):
    """从 URL 取 slug（去掉末尾 index.md）。"""
    u = url.rstrip("/")
    if u.endswith("index.md"):
        u = u[: -len("/index.md")]
    return u.rsplit("/", 1)[-1] or "article"


def merge_new(site, listing, dry=False):
    """把「官网有、本地没有」的追加进 manifest。返回新增条目列表。"""
    raw = load_raw(site)
    like_otel = isinstance(raw, dict) and "articles" not in raw
    arts = as_articles(raw)

    have_url = {a.get("url", "").rstrip("/") for a in arts if a.get("url")}
    have_slug = {a.get("slug", "") for a in arts if a.get("slug")}

    max_no = 0
    for a in arts:
        try:
            max_no = max(max_no, int(a.get("no") or 0))
        except (TypeError, ValueError):
            pass

    added = []
    for url, title, date in listing:
        u = url.rstrip("/")
        if not u or u in have_url:
            continue
        slug = slug_of(u)
        if slug in have_slug:
            continue
        year = (date or "")[:4] or "0000"
        max_no += 1
        fn = f"{slug}.md" if site == "otel" else f"{max_no:03d}-{slug}.md"
        added.append({
            "title": title, "url": u, "slug": slug, "date": date,
            "year": year, "no": max_no, "filename": fn,
        })
        have_url.add(u)
        have_slug.add(slug)

    if added and not dry:
        arts.extend(added)
        save_articles(site, arts, like_otel)
    return added


def stage_new(site):
    """抓新增文章的正文到 .staging（复用各站 fetch.py --stage）。"""
    base = os.path.join(ROOT, f"blogs-{site}")
    fetch = os.path.join(base, "scripts", "fetch.py")
    if not os.path.exists(fetch):
        return False, ["无 scripts/fetch.py，需手工抓取"]
    try:
        p = subprocess.run([sys.executable, "scripts/fetch.py", "--stage"],
                           cwd=base, capture_output=True, text=True, timeout=3600)
        tail = ((p.stdout or "") + (p.stderr or "")).strip().splitlines()[-6:]
        return p.returncode == 0, tail
    except subprocess.TimeoutExpired:
        return False, ["抓取超时"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", choices=SITES)
    ap.add_argument("--check", action="store_true", help="只报告，不写文件不抓取")
    ap.add_argument("--no-stage", action="store_true", help="只更新 manifest")
    ap.add_argument("--pool-dir", default=".work")
    a = ap.parse_args()

    sites = [a.site] if a.site else SITES
    failed = []
    total_new = total_pending = 0

    for s in sites:
        print(f"\n===== blogs-{s} =====")
        listing = fetch_site_listing(s)
        if listing is None:
            print("  [SKIP] 无法获取官网列表（网络或脚本问题）")
            failed.append(s)
            listing = []

        added = merge_new(s, listing, dry=a.check)
        total_new += len(added)
        print(f"  官网列出 {len(listing)} 篇；新增 {len(added)} 篇"
              + ("（--check，未写入）" if a.check else ""))

        if added and a.check:
            for x in added[:10]:
                print(f"    + {x['date']}  {x['title'][:60] or x['slug']}")

        if added and not a.check and not a.no_stage:
            ok, tail = stage_new(s)
            print(f"  [{'OK ' if ok else 'FAIL'}] 抓取新增正文")
            for l in tail:
                print(f"        {l}")
            if not ok:
                failed.append(s)

        ms = missing_source(s)
        pd = pending(s)
        total_pending += len(pd)
        print(f"  待译 {len(pd)} 篇" + (f"，缺原文 {len(ms)} 篇" if ms else ""))

        if pd and not a.check:
            os.makedirs(os.path.join(ROOT, a.pool_dir), exist_ok=True)
            pool = os.path.join(ROOT, a.pool_dir, f"pool-{s}.json")
            with open(pool, "w", encoding="utf-8") as f:
                json.dump(pd, f, ensure_ascii=False, indent=1)
            print(f"  待办池 → {pool}")

    print(f"\n===== 合计：新增 {total_new} 篇，待译 {total_pending} 篇 =====")
    if total_pending:
        print("\n下一步：按 AGENTS.md「增量同步」一节，并发派 agent 翻译待办池，")
        print("       再跑 verify_batch.py 校验、update_readme.py 刷新索引、site/deploy.sh 部署。")
    if failed:
        print(f"\n注意：以下站点抓取失败，新增可能不完整：{', '.join(sorted(set(failed)))}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
