"""按 manifest 的 date 建年份目录，并统计每个年份的待译文件数"""
import json
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
man = json.load(open(os.path.join(ROOT, '_manifest.json'), encoding='utf-8'))
by = {}
for a in man['articles']:
    y = a.get('year') or a['date'][:4]
    by[y] = by.get(y, 0) + 1
for y in sorted(by):
    os.makedirs(os.path.join(ROOT, y), exist_ok=True)
    print(f'{y}: {by[y]} 篇')
print('total:', sum(by.values()))

# staging 目录里的年份分布
st = os.path.join(ROOT, '.staging')
if os.path.isdir(st):
    d = {}
    for f in os.listdir(st):
        a = next((x for x in man['articles'] if x['filename'] == f), None)
        if a:
            y = a.get('year') or a['date'][:4]
            d[y] = d.get(y, 0) + 1
    print('staging 已抓:', dict(sorted(d.items())))
