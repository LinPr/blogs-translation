import re

import requests

H = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
                   '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
t = requests.get('https://kubernetes.io/en/sitemap.xml', headers=H, timeout=60).text
open('/tmp/k8s_sitemap.xml', 'w', encoding='utf-8').write(t)
print('len', len(t))
print('loc total:', t.count('<loc>'))
print('blog loc:', len(re.findall(r'<loc>[^<]*/blog/', t)))
print('blog anywhere:', len(re.findall(r'/blog/\d{4}/\d{2}/\d{2}/', t)))
print('\n--- first 1200 chars ---')
print(t[:1200])
print('\n--- a blog entry block ---')
i = t.find('/blog/20')
print(t[max(0, i - 300):i + 900])
