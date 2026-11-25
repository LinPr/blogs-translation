import json
import re

import requests

H = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
                   '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
r = requests.get('https://kubernetes.io/en/sitemap.xml', headers=H, timeout=120)
r.encoding = 'utf-8'
locs = re.findall(r'<loc>(https://kubernetes\.io/blog/[^<]+)</loc>', r.text)
man = json.load(open('_manifest.json', encoding='utf-8'))['articles']
have = {a['url'] for a in man}
miss = [u for u in locs if (u if u.endswith('/') else u + '/') not in have]
print('manifest:', len(man), 'sitemap locs:', len(locs))
print('missing from manifest:')
for u in miss:
    print('  ', u)
