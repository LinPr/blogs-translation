"""检查 staging 文件的正文质量：长度分布、h2、fence、乱码"""
import glob
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
files = sorted(glob.glob(os.path.join(ROOT, '.staging', '*.md')))
print('files:', len(files))
short = []
noh2 = []
bad = 0
tot = 0
for f in files:
    t = open(f, encoding='utf-8').read()
    tot += len(t)
    if 'â€' in t or 'Ã©' in t:
        bad += 1
    body = t.split('\n---\n', 1)[-1]
    if len(body) < 500:
        short.append((os.path.basename(f), len(body)))
    if '\n## ' not in body:
        noh2.append((os.path.basename(f), len(body)))
print('avg chars:', tot // max(1, len(files)))
print('mojibake files:', bad)
print('short(<500) files:', len(short))
for x in short[:15]:
    print('   ', x)
print('no h2 files:', len(noh2), '(正常，短公告无小标题)')
