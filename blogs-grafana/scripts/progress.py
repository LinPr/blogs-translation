"""统计各编号区间的完成情况与缺口"""
import json
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
man = json.load(open(os.path.join(ROOT, '_manifest.json'), encoding='utf-8'))['articles']
done = set()
missing = []
for a in man:
    y = a.get('year') or a['date'][:4]
    p = os.path.join(ROOT, y, a['filename'])
    if os.path.exists(p):
        done.add(a['no'])
    else:
        missing.append((a['no'], a['date'], a['filename']))

print(f'总计 {len(man)}  已完成 {len(done)}  缺口 {len(missing)}')
st = os.path.join(ROOT, '.staging')
ready = set()
if os.path.isdir(st):
    names = set(os.listdir(st))
    for a in man:
        if a['filename'] in names:
            ready.add(a['no'])
print(f'staging 已就绪 {len(ready)}')

rem = [m for m in missing if m[0] in ready]
print(f'缺口且已 staging（可立即翻译）{len(rem)} 篇')

# 连续区间
runs = []
start = prev = None
for n, d, f in rem:
    if start is None:
        start = prev = n
    elif n == prev + 1:
        prev = n
    else:
        runs.append((start, prev))
        start = prev = n
if start is not None:
    runs.append((start, prev))
print(f'可翻译连续区间 {len(runs)} 段:')
for a, b in runs:
    print(f'  {a:04d}-{b:04d}  ({b-a+1} 篇)')
