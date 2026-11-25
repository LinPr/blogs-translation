#!/usr/bin/env python3
"""把正文里的裸尖括号伪标签转义成 HTML 实体，避免 Hugo 当成 HTML 标签。

背景
----
`site/hugo.toml` 里 `markup.goldmark.renderer.unsafe = true`（为了让 `{{< figure >}}`
以外的原始 HTML 也能渲染）。代价是正文里形如 `<service>`、`<namespace>` 的
**占位符写法**会被 Goldmark 当作未闭合的 HTML 标签，某些情况下导致单页渲染
超时甚至整站构建失败（曾出现 034-using-kubernetes-namespaces-to-manage.md）。

修法
----
把 `&`、`<`、`>` 在**非代码、非 shortcode 行**上转义为 `&lt;` / `&gt;` / `&amp;`，
但保留：
  - fenced code block（``` 与 ~~~ 之间）
  - 行内 code span（`...`）
  - `{{< shortcode >}}` 与 `{{% shortcode %}}`
  - 已经是 HTML 实体的部分
  - 真正的 HTML 标签白名单（br、img、a、details、summary、div、span、table 等）

用法：
    python3 tools/fix_angle_brackets.py --scan
    python3 tools/fix_angle_brackets.py --dry 3
    python3 tools/fix_angle_brackets.py --apply
    python3 tools/fix_angle_brackets.py --apply --site kubernetes
"""
import argparse
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES = ["otel", "grafana", "victoriametrics", "kubernetes", "cncf"]

# 真 HTML 标签放行（小写，允许属性）
HTML_TAGS = {
    "a", "abbr", "b", "blockquote", "br", "caption", "code", "dd", "del", "details",
    "div", "dl", "dt", "em", "figcaption", "figure", "h1", "h2", "h3", "h4", "h5",
    "h6", "hr", "i", "img", "ins", "kbd", "li", "mark", "ol", "p", "pre", "q", "s",
    "samp", "small", "span", "strong", "sub", "summary", "sup", "table", "tbody",
    "td", "tfoot", "th", "thead", "tr", "u", "ul", "var", "video", "source", "iframe",
}

RE_TAG = re.compile(r"<\s*/?\s*([a-zA-Z][a-zA-Z0-9-]*)([^<>]{0,200})?>")
RE_INLINE_CODE = re.compile(r"`[^`\n]*`")


# 只匹配「像 HTML 伪标签」的尖括号：<name> 或 <name.attr>，名字由字母开头、
# 不含空格与斜杠。这样不会误伤引用块行首的 `>`、markdown 链接的 >、箭头等。
RE_PSEUDO = re.compile(r"<([a-zA-Z][a-zA-Z0-9_]*)((?:\.[a-zA-Z][a-zA-Z0-9_]*)*)>")


def escape_outside(text):
    """把伪标签 <foo> / <foo.bar> 转成 &lt;foo&gt;，其余原样。"""
    def repl(m):
        name = m.group(1)
        if name.lower() in HTML_TAGS:
            return m.group(0)          # 真标签保留
        return "&lt;" + m.group(1) + m.group(2) + "&gt;"
    return RE_PSEUDO.sub(repl, text)


def fix_line(line):
    """转义一行：跳过 shortcode，保护行内 code span。"""
    if "{{<" in line or "{{%" in line:
        # shortcode 行里通常没有需要转义的内容，保守起见整行不动
        return line
    parts = []
    last = 0
    for m in RE_INLINE_CODE.finditer(line):
        parts.append(escape_outside(line[last:m.start()]))
        parts.append(m.group(0))                # 行内 code 原样
        last = m.end()
    parts.append(escape_outside(line[last:]))
    return "".join(parts)


def fix_text(text):
    lines = text.split("\n")
    out = []
    in_fence = False
    fence_mark = ""
    changed = 0
    for line in lines:
        stripped = line.lstrip()
        if not in_fence and stripped.startswith(("```", "~~~")):
            in_fence = True
            fence_mark = stripped[:3]
            out.append(line)
            continue
        if in_fence:
            out.append(line)
            if stripped.startswith(fence_mark):
                in_fence = False
            continue
        new = fix_line(line)
        if new != line:
            changed += 1
        out.append(new)
    return "\n".join(out), changed


def iter_files(site):
    for f in sorted(glob.glob(os.path.join(ROOT, f"blogs-{site}", "20*", "*.md"))):
        yield f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--dry", type=int, default=0)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    sites = [a.site] if a.site else SITES
    total_files = total_lines = 0
    shown = 0

    for s in sites:
        for f in iter_files(s):
            with open(f, encoding="utf-8") as fh:
                text = fh.read()
            new, changed = fix_text(text)
            if not changed:
                continue
            total_files += 1
            total_lines += changed
            rel = os.path.relpath(f, ROOT)
            if a.scan:
                print(f"{changed:4d}  {rel}")
            elif a.dry:
                if shown < a.dry:
                    shown += 1
                    print(f"===== {rel}（{changed} 行）=====")
                    for o, n in zip(text.split("\n"), new.split("\n")):
                        if o != n:
                            print(f"  - {o[:160]}")
                            print(f"  + {n[:160]}")
                    print()
            elif a.apply:
                with open(f, "w", encoding="utf-8") as fh:
                    fh.write(new)

    verb = "命中" if (a.scan or a.dry) else ("已修" if a.apply else "命中")
    print(f"\n{verb} {total_files} 个文件，共 {total_lines} 行")


if __name__ == "__main__":
    main()
