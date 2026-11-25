#!/usr/bin/env python3
"""从待办池里原子地领取 N 篇，供并发 agent 各自领活。

用法：
    python3 tools/claim.py .work/pend-grafana.json 12 --out .work/claimed.json
    python3 tools/claim.py .work/pend-grafana.json 12 --out .work/claimed.json --dry-run

行为：
  - 读 pend 文件（[{src,dst,url,date,...}, ...]）
  - 跳过 dst 已存在 的条目（被别人翻完了）
  - 取前 N 篇，从 pend 文件中移除，写入 --out
  - 并发安全：用 fcntl 文件锁，多个进程同时领不会重复

为什么不直接在 workflow 里读文件？
  workflow 脚本没有文件系统权限，只能靠 agent 跑命令。所以把「领活」
  做成一次 bash 调用，agent 在同一个原子操作里拿到属于自己的清单。
"""
import argparse
import fcntl
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pool")
    ap.add_argument("n", type=int)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    pool_path = os.path.join(ROOT, a.pool) if not os.path.isabs(a.pool) else a.pool
    lock_path = pool_path + ".lock"

    with open(lock_path, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        with open(pool_path, encoding="utf-8") as f:
            pool = json.load(f)
        pool = [it for it in pool
                if not os.path.exists(os.path.join(ROOT, it["dst"]))]
        take, rest = pool[:a.n], pool[a.n:]
        if not a.dry_run:
            with open(pool_path, "w", encoding="utf-8") as f:
                json.dump(rest, f, ensure_ascii=False, indent=1)
        fcntl.flock(lk, fcntl.LOCK_UN)

    out_path = os.path.join(ROOT, a.out) if not os.path.isabs(a.out) else a.out
    if not a.dry_run:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(take, f, ensure_ascii=False, indent=1)

    for it in take:
        print(it["dst"])
    print(f"# claimed {len(take)}, remaining {len(rest)}", file=sys.stderr)


if __name__ == "__main__":
    main()
