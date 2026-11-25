import re
import sys

import requests

H = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
                   '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
s = requests.Session()
s.headers.update(H)

for u in ['https://kubernetes.io/sitemap.xml',
          'https://kubernetes.io/en/sitemap.xml',
          'https://www.cncf.io/sitemap.xml',
          'https://www.cncf.io/blog/']:
    try:
        r = s.get(u, timeout=45)
        print(u, '->', r.status_code, len(r.text))
        if r.status_code == 200:
            n = len(re.findall(r'/blog/\d{4}/\d{2}/\d{2}/', r.text))
            print('   dated blog urls:', n)
            m = re.findall(r'loc>([^<]*/blog/\d{4}/\d{2}/\d{2}/[^<]*)<', r.text)
            print('   sample:', m[:2])
    except Exception as e:  # noqa: BLE001
        print(u, 'ERR', str(e)[:80])
    sys.stdout.flush()
