#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成翻译批次清单：把 .staging 里尚未翻译的文件按 40 篇一批切分。

用法：
  python3 scripts/mkbatch.py grafana 0 40      # 生成第 0 批（40 篇）
  python3 scripts/mkbatch.py grafana --count   # 统计待翻译总数
"""
import os, sys, json, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES = {
    'grafana': 'blogs-grafana',
    'kubernetes': 'blogs-kubernetes',
    'cncf': 'blogs-cncf',
    'victoriametrics': 'blogs-victoriametrics',
    'otel': 'blogs-otel',
}


def load_manifest(base):
    p = os.path.join(base, '_manifest.json')
    if not os.path.exists(p):
        return []
    m = json.load(open(p, encoding='utf-8'))
    out = []
    if isinstance(m, dict):
        for k, v in m.items():
            if isinstance(v, list):
                for it in v:
                    it = dict(it)
                    it.setdefault('year', k)
                    out.append(it)
            elif isinstance(v, dict):
                out.append(dict(v, year=k))
    elif isinstance(m, list):
        out = m
    return out


def staging_files(base):
    sd = os.path.join(base, '.staging')
    if not os.path.isdir(sd):
        return []
    return sorted(f for f in os.listdir(sd) if f.endswith('.md'))


def done_set(base):
    """已翻译的文件名（去掉编号前缀前的完全名）"""
    s = set()
    for y in sorted(os.listdir(base)):
        d = os.path.join(base, y)
        if not (os.path.isdir(d) and len(y) == 4 and y.isdigit()):
            continue
        for f in os.listdir(d):
            if f.endswith('.md'):
                s.add(f)
    return s


def pending(site):
    base = os.path.join(ROOT, SITES[site])
    done = done_set(base)
    return [f for f in staging_files(base) if f not in done]


def year_of(base, fname):
    """从 manifest 找年份，找不到就从 staging 头部发布日期取"""
    for it in load_manifest(base):
        fn = it.get('filename') or it.get('slug') or ''
        if fn == fname or fn + '.md' == fname:
            y = str(it.get('date') or it.get('year') or '')[:4]
            if y.isdigit():
                return y
    sd = os.path.join(base, '.staging', fname)
    if os.path.exists(sd):
        head = open(sd, encoding='utf-8').read(800)
        m = re.search(r'发布日期[：:]\s*(\d{4})', head)
        if m:
            return m.group(1)
    m = re.match(r'^(\d{3})', fname)
    return '2024'


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    site = sys.argv[1]
    base = os.path.join(ROOT, SITES[site])
    pend = pending(site)
    if '--count' in sys.argv:
        print(site, 'pending', len(pend))
        return
    start = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    size = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    chunk = pend[start:start + size]
    for f in chunk:
        print(year_of(base, f) + '/' + f)


if __name__ == '__main__':
    main()
