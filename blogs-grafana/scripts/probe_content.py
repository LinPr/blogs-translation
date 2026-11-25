import re
import sys

sys.path.insert(0, 'scripts')
import fetch as F  # noqa: E402

url = 'https://grafana.com/blog/10-things-you-didnt-know-about-logql/'
html = F.fetch(url)
print('html len:', len(html))

from bs4 import BeautifulSoup  # noqa: E402
soup = BeautifulSoup(html, 'lxml')
for sel in F.CONTENT_SELECTORS:
    el = soup.select_one(sel)
    print(f'{sel:45s} -> {"None" if el is None else len(el.get_text())}')

title, date, body = F.parse_article(html)
print('\ntitle:', title)
print('date:', date)
print('body len:', len(body))
print('h2 count:', body.count('\n## '))
print('fence count:', body.count('```'))
print('mojibake:', body.count('â€'))
print('\n---- first 900 ----')
print(body[:900])
print('\n---- last 500 ----')
print(body[-500:])
