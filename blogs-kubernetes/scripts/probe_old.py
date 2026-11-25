import re
import sys

import requests

H = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
                   '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
s = requests.Session()
s.headers.update(H)

# sitemap 里 blog loc 的年份分布
t = open('/tmp/k8s_sitemap.xml', encoding='utf-8').read()
locs = re.findall(r'<loc>(https://kubernetes\.io/blog/[^<]+)</loc>', t)
print('blog locs:', len(locs))
by = {}
for u in locs:
    m = re.search(r'/blog/(\d{4})/', u)
    if m:
        by[m.group(1)] = by.get(m.group(1), 0) + 1
    else:
        print('  ODD:', u)
print('年分布:', dict(sorted(by.items())))

# 尝试其他 sitemap
for u in ['https://kubernetes.io/sitemap.xml',
          'https://kubernetes.io/en/sitemap-blog.xml',
          'https://kubernetes.io/blog/sitemap.xml',
          'https://kubernetes.io/blog/index.xml',
          'https://kubernetes.io/blog/page/1/',
          'https://kubernetes.io/blog/']:
    try:
        r = s.get(u, timeout=40)
        c = len(re.findall(r'/blog/(\d{4})/(\d{2})/(\d{2})/', r.text))
        print(f'{u:55s} {r.status_code} {len(r.text):8d} dated={c}')
    except Exception as e:  # noqa: BLE001
        print(f'{u:55s} ERR {str(e)[:50]}')
    sys.stdout.flush()
