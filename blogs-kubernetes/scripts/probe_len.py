import re

import requests

H = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
                   '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
r = requests.get('https://kubernetes.io/en/sitemap.xml', headers=H, timeout=120)
r.encoding = 'utf-8'
t = r.text
print('status', r.status_code, 'len', len(t))
locs = re.findall(r'<loc>(https://kubernetes\.io/blog/[^<]+)</loc>', t)
print('blog locs', len(locs))
by = {}
for u in locs:
    m = re.search(r'/blog/(\d{4})/', u)
    y = m.group(1) if m else 'X'
    by[y] = by.get(y, 0) + 1
print('年分布', dict(sorted(by.items())))
# 解析成 slug 看是否 777 唯一
slugs = set()
for u in locs:
    m = re.match(r'https://kubernetes\.io/blog/(\d{4})/(\d{2})/(\d{2})/([^/]+)/?$', u)
    if m:
        slugs.add((m.group(1), m.group(2), m.group(3), m.group(4)))
print('parsed unique', len(slugs))
print('unparsed', [u for u in locs if not re.match(r'https://kubernetes\.io/blog/\d{4}/\d{2}/\d{2}/[^/]+/?$', u)][:5])
