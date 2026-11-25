import json
import re
import sys

import requests

H = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
                   '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
s = requests.Session()
s.headers.update(H)


def page_posts(n):
    u = f'https://grafana.com/blog/?pg=blog&page={n}'
    r = s.get(u, timeout=45)
    t = r.text
    urls = re.findall(r'"url":"(https://grafana\.com/?blog/[^"]+)"', t)
    dates = re.findall(r'"datePublished":"([\d-]+)', t)
    # pagination max
    nums = [int(x) for x in re.findall(r'page=(\d+)', t)]
    return len(urls), (min(dates) if dates else None), (max(dates) if dates else None), (max(nums) if nums else 0), urls[:1]


for n in [1, 2, 40, 45, 50, 52, 53, 60, 100]:
    try:
        c, dmin, dmax, mx, first = page_posts(n)
        print(f'page {n:4d}: posts={c:3d} date {dmin} .. {dmax}  maxpage_in_html={mx}  first={first}')
    except Exception as e:
        print(f'page {n:4d}: ERR {e}')
    sys.stdout.flush()
