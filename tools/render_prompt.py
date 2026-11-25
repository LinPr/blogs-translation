#!/usr/bin/env python3
"""从批次 JSON 里渲染出某个批次的 subagent prompt。

用法：
    python3 tools/render_prompt.py .work/batches/all-grafana.json 3
    python3 tools/render_prompt.py .work/batches/all-grafana.json 3 --items-only

输出直接粘给 subagent。`--items-only` 只打印 SRC -> DST 行，便于嵌进自己的模板。
"""
import argparse
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def render(batch):
    rows = []
    for it in batch["items"]:
        rows.append(f"{it['src']} -> {it['dst']}")
        rows.append(f"    url: {it['url']}   date: {it['date']}")
    return "\n".join(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("batches")
    ap.add_argument("idx", type=int)
    ap.add_argument("--items-only", action="store_true")
    a = ap.parse_args()

    with open(a.batches, encoding="utf-8") as f:
        batches = json.load(f)
    b = batches[a.idx]
    items = render(b)

    if a.items_only:
        print(items)
        return

    tpl = os.path.join(ROOT, ".work", "PROMPT_TRANSLATE.md")
    with open(tpl, encoding="utf-8") as f:
        text = f.read()
    print(text.replace("{{ITEMS}}", items)
              .replace("<SECTION>", b.get("section", b["site"])))


if __name__ == "__main__":
    main()
