import json
import sys

sys.path.insert(0, 'scripts')
import fetch as F  # noqa: E402
from bs4 import BeautifulSoup  # noqa: E402

man = json.load(open('_manifest.json', encoding='utf-8'))['articles']
targets = ['mimir-s-next-gen', 'grafana-its-rocket-science']
for tg in targets:
    a = next(x for x in man if tg in x['slug'])
    html = F.fetch(a['url'])
    soup = BeautifulSoup(html, 'lxml')
    print('=' * 70)
    print(a['url'])
    for sel in ['div.rich-text', '[class*="rich-text"]']:
        el = soup.select_one(sel)
        print(f'  {sel:25s} elems={len(soup.select(sel))} len={0 if el is None else len(el.get_text())}')
    els = soup.select('div.rich-text')
    for i, el in enumerate(els):
        classes = ' '.join(el.get('class', []))[:70]
        print(f'   [{i}] classes="{classes}" textlen={len(el.get_text())} '
              f'h2={len(el.select("h2"))} pre={len(el.select("pre"))}')
    t, d, b = F.parse_article(html)
    print('  parsed body len:', len(b))
    print('  --- body ---')
    print(b[:1200])
