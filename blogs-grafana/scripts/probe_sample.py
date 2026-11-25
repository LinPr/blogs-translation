import json
import sys

sys.path.insert(0, 'scripts')
import fetch as F  # noqa: E402

man = json.load(open('_manifest.json', encoding='utf-8'))['articles']
# 抽 2014 / 2016 / 2019 / 2021 / 2024 / 2026 各一篇
picks = []
for y in ['2014', '2016', '2019', '2021', '2024', '2026']:
    for a in man:
        if a['date'].startswith(y):
            picks.append(a)
            break

for a in picks:
    try:
        html = F.fetch(a['url'])
        t, d, b = F.parse_article(html)
        print(f'{a["date"]} {a["slug"][:45]:47s} body={len(b):6d} h2={b.count(chr(10)+"## "):3d} '
              f'fence={b.count("```"):3d} moji={b.count("â€")}')
    except Exception as e:  # noqa: BLE001
        print(f'{a["date"]} {a["slug"][:45]:47s} ERR {str(e)[:60]}')
