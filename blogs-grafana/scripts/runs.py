"""列出 staging 中已就绪的编号区间，供分批派发使用"""
import json
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
man = json.load(open(os.path.join(ROOT, '_manifest.json'), encoding='utf-8'))['articles']
by_no = {a['no']: a for a in man}
st = os.path.join(ROOT, '.staging')
ready = set()
for f in os.listdir(st):
    a = next((x for x in man if x['filename'] == f), None)
    if a:
        ready.add(a['no'])

# 找连续区间
runs = []
start = None
prev = None
for n in sorted(ready):
    if start is None:
        start = prev = n
    elif n == prev + 1:
        prev = n
    else:
        runs.append((start, prev))
        start = prev = n
if start is not None:
    runs.append((start, prev))
print('ready:', len(ready), 'total:', len(man))
print('runs (共 %d 段):' % len(runs))
for a, b in runs:
    ya = by_no[a]['date'][:4]
    yb = by_no[b]['date'][:4]
    print(f'  {a:04d}-{b:04d}  ({b-a+1:3d} 篇)  {ya} .. {yb}')
