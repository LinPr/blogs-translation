#!/usr/bin/env python3
"""检查批次产出缺口：哪些 dst 还没写出来 / 写得不合格。

用法：
    python3 tools/check_batch.py .work/batches/b3-grafana.json 12
    python3 tools/check_batch.py .work/batches/b3-grafana.json 12 --missing-only

退出码：0 = 全部达标；1 = 有缺口（缺文件或有硬伤）。

设计用途：workflow 里每个 agent 跑完后调用它判定成败，
只把失败的文件重派，避免「agent 说完成了但文件没落盘」这种静默失败。
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from verify_batch import check  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("batches")
    ap.add_argument("idx", type=int)
    ap.add_argument("--missing-only", action="store_true",
                    help="只报缺失的文件，不跑内容校验")
    a = ap.parse_args()

    with open(a.batches, encoding="utf-8") as f:
        data = json.load(f)
    # 兼容两种形状：批次列表 [{items:[...]}]，或 claim.py 输出的裸条目数组
    if isinstance(data, list) and data and "items" not in data[0]:
        b = {"items": data}
    else:
        b = data[a.idx]

    missing, bad = [], []
    for it in b["items"]:
        p = os.path.join(ROOT, it["dst"])
        if not os.path.exists(p):
            missing.append(it["dst"])
            continue
        if a.missing_only:
            continue
        hard, _soft = check(p)
        if hard:
            bad.append((it["dst"], hard))

    if missing:
        print("MISSING:")
        for m in missing:
            print("  " + m)
    if bad:
        print("BAD:")
        for p, h in bad:
            print(f"  {p}: {'; '.join(h)}")
    if not missing and not bad:
        print(f"OK {len(b['items'])} 篇全部达标")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
