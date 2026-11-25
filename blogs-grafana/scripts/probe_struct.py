import re
import sys

sys.path.insert(0, 'scripts')
import fetch as F  # noqa: E402

url = 'https://grafana.com/blog/10-things-you-didnt-know-about-logql/'
html = F.fetch(url)
open('/tmp/gf_art.html', 'w', encoding='utf-8').write(html)

# 该文的独有句子
probe = 'LogQL'
print('probe count:', html.count(probe))

# 找 body 里的主要 div 类名统计
from collections import Counter
classes = Counter()
for m in re.finditer(r'<div[^>]*class="([^"]+)"', html):
    classes[m.group(1)] += 1
print('\n=== top div classes ===')
for c, n in classes.most_common(40):
    print(f'{n:4d}  {c[:100]}')
