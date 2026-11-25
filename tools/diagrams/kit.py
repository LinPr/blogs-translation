"""预验证的示意图生成器：传标签即可出图，不用手算坐标。

设计动机
--------
`svglib.py` 是画笔，但每张图都要手算坐标再截图检查，一篇博客光画图就要
好几分钟。这里把技术博客里最高频的几种结构（流水线、分层、对比、扇出、
带反馈的循环）做成参数化构造器，坐标由代码算，版式已经目视验证过。

用法
----
```python
import sys; sys.path.insert(0, 'tools/diagrams')
from kit import flow, layers, compare, fanout, loop_flow

flow(
    ['应用 SDK', 'Collector', '后端存储'],
    title='数据流向',
    sub='三种信号共用一条 OTLP 通道',
    notes=['OTLP', 'OTLP'],
    out='site/static/images/posts/grafana/x/01-flow.svg',
)
```

每个构造器最后两个参数都是 `out`（SVG 路径）和可选的 `shot`（PNG 路径）。
`shot` 给了就截图，方便抽查；版式已经验证过，通常不必逐张看。

约定
----
- 画布宽度自动按内容算，落在 760–1000 之间。
- 白底铺满（站点有深色模式）。
- 配色沿用 svglib 的语义常量。
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from svglib import (BLUE, GRAY, GREEN, LINE, MUTED, ORANGE, TEAL, VIOLET,  # noqa: E402
                    Canvas, screenshot, tw, wrap)

PALETTE = [BLUE, TEAL, VIOLET, GREEN, ORANGE, GRAY]


def _save(c: Canvas, out: str, shot: str | None):
    c.save(out, shot)
    return out


def _fit_width(w: float, lo: int = 760, hi: int = 1000) -> int:
    return int(max(lo, min(hi, w)))


# ---------------------------------------------------------------- 横向流水线
def flow(steps, title='', sub='', notes=None, note_fs=11.5,
         box_w=170, box_h=74, gap=None, out='out.svg', shot=None,
         colors=None, caption_each=None):
    """横向流水线：一排方框，框间带箭头，箭头上可标协议/动作。

    steps        : ['A', 'B', 'C'] 或 [('A', '说明'), ...]
    notes        : 箭头上的标注，长度 = len(steps)-1
    colors       : 每框配色，默认循环调色板
    caption_each : 每框下方的小字说明，长度同 steps
    """
    steps = [s if isinstance(s, tuple) else (s, '') for s in steps]
    notes = notes or [''] * max(0, len(steps) - 1)
    colors = colors or [PALETTE[i % len(PALETTE)] for i in range(len(steps))]

    n = len(steps)
    # 间距按箭头标注的实际宽度撑开：标注宽度 + 留白，且不小于默认 54
    if gap is None:
        need = [tw(x, note_fs) + 34 for x in notes] or [54]
        gap = max(54, int(max(need)))
    pad = 40
    max_w = _fit_width(10 ** 6, hi=1000)      # 画布上限 1000
    total_w = n * box_w + (n - 1) * gap
    # 内容超宽时等比收窄，避免框被画布裁掉
    avail = max_w - 2 * pad
    if total_w > avail:
        k = avail / total_w
        box_w = max(96, int(box_w * k))
        gap = max(28, int(gap * k))
        total_w = n * box_w + (n - 1) * gap
    W = _fit_width(total_w + 2 * pad)
    x0 = (W - total_w) / 2
    top = 100 if title else 50
    H = int(top + box_h + 70 + (28 if caption_each else 0))

    c = Canvas(W, H)
    if title:
        c.title(title, sub or None)

    for i, (head, body) in enumerate(steps):
        x = x0 + i * (box_w + gap)
        c.rect(x, top, box_w, box_h, colors[i])
        c.text(x + box_w / 2, top + 26, head, 13.5, colors[i][0], "middle", True)
        rows = wrap(body, 11.5, box_w - 22) if body else []
        for k, row in enumerate(rows[:3]):
            c.text(x + box_w / 2, top + 46 + k * 15, row, 11.5, MUTED, "middle")
        if caption_each:
            c.text(x + box_w / 2, top + box_h + 22, caption_each[i],
                   11.5, MUTED, "middle")

        if i < n - 1:
            ax1 = x + box_w + 6
            ax2 = x + box_w + gap - 6
            ay = top + box_h / 2
            c.arrow([(ax1, ay), (ax2, ay)])
            if notes[i]:
                # 标签居中于箭头，但若宽度超过间隙就缩小字号，避免压到框
                lw = tw(notes[i], note_fs)
                room = ax2 - ax1 - 4
                fs = note_fs
                if lw > room:
                    fs = max(9.5, note_fs * room / lw)
                c.text((ax1 + ax2) / 2, ay - 8, notes[i], fs, MUTED, "middle")

    return _save(c, out, shot)


# ---------------------------------------------------------------- 纵向分层
def layers(rows, title='', sub='', out='out.svg', shot=None,
           box_w=560, left_label_w=0, gap=18):
    """纵向分层：自上而下的堆叠结构，右侧可带箭头标注。

    rows : [(层名, 说明, color), ...]
    """
    pad = 40
    W = _fit_width(box_w + 2 * pad + left_label_w)
    top = 100 if title else 50
    rows = [(nm, bd, cl if cl else PALETTE[i % len(PALETTE)])
            for i, (nm, bd, cl) in enumerate(rows)]
    heights = []
    for _name, body, _color in rows:
        nrows = len(wrap(body, 12, box_w - 40)) if body else 0
        heights.append(max(64, 30 + nrows * 17 + 16))
    H = int(top + sum(heights) + gap * (len(rows) - 1) + 40)

    c = Canvas(W, H)
    if title:
        c.title(title, sub or None)

    y = top
    x = (W - box_w) / 2
    for i, (name, body, color) in enumerate(rows):
        h = heights[i]
        c.rect(x, y, box_w, h, color)
        c.text(x + 20, y + 26, name, 13.5, color[0], bold=True)
        rr = wrap(body, 12, box_w - 40) if body else []
        for k, row in enumerate(rr):
            c.text(x + 20, y + 48 + k * 17, row, 12, MUTED)
        if i < len(rows) - 1:
            cx = x + box_w / 2
            c.arrow([(cx, y + h + 2), (cx, y + h + gap - 2)])
        y += h + gap

    return _save(c, out, shot)


# ---------------------------------------------------------------- 左右对比
def compare(left, right, title='', sub='', out='out.svg', shot=None,
            col_w=360, gap=70):
    """左右并排对比。left/right = {'head':..., 'items': [...], 'color': ...}"""
    pad = 40
    W = _fit_width(2 * col_w + gap + 2 * pad)
    top = 110 if title else 60

    def col_h(spec):
        return 44 + sum(24 for _ in spec['items']) + 18

    h = max(col_h(left), col_h(right))
    H = int(top + h + 50)

    c = Canvas(W, H)
    if title:
        c.title(title, sub or None)

    lx = (W - (2 * col_w + gap)) / 2
    rx = lx + col_w + gap
    for x, spec in ((lx, left), (rx, right)):
        color = spec.get('color') or BLUE
        c.rect(x, top, col_w, h, color)
        c.text(x + 20, top + 28, spec['head'], 14, color[0], bold=True)
        for k, it in enumerate(spec['items']):
            c.text(x + 20, top + 54 + k * 24, '· ' + it, 12, MUTED)

    # 中间的 vs
    mx = lx + col_w + gap / 2
    c.text(mx, top + h / 2 + 4, 'vs', 13, LINE, "middle", True)

    return _save(c, out, shot)


# ---------------------------------------------------------------- 一源多宿
def fanout(source, targets, title='', sub='', out='out.svg', shot=None,
           src_body='', target_body=None, out_notes=None):
    """一个来源扇出到多个下游（右向）。"""
    tbody = target_body or [''] * len(targets)
    onotes = out_notes or [''] * len(targets)

    src_w, tgt_w = 200, 300
    gap = 120
    pad = 40
    max_w = 1000
    total = src_w + gap + tgt_w
    if total + 2 * pad > max_w:
        k = (max_w - 2 * pad) / total
        src_w = max(120, int(src_w * k))
        tgt_w = max(160, int(tgt_w * k))
        gap = max(50, int(gap * k))
    W = _fit_width(src_w + gap + tgt_w + 2 * pad)
    row_h = 68
    row_gap = 16
    top = 100 if title else 50
    block_h = len(targets) * row_h + (len(targets) - 1) * row_gap
    H = int(top + max(block_h, 90) + 50)

    c = Canvas(W, H)
    if title:
        c.title(title, sub or None)

    sx = pad
    sy = top + block_h / 2 - 45
    c.rect(sx, sy, src_w, 90, BLUE)
    c.text(sx + src_w / 2, sy + 28, source, 13.5, BLUE[0], "middle", True)
    for k, row in enumerate(wrap(src_body, 11.5, src_w - 24)[:3]):
        c.text(sx + src_w / 2, sy + 50 + k * 15, row, 11.5, MUTED, "middle")

    for i, t in enumerate(targets):
        ty = top + i * (row_h + row_gap)
        tx = sx + src_w + gap
        color = PALETTE[(i + 1) % len(PALETTE)]
        c.rect(tx, ty, tgt_w, row_h, color)
        c.text(tx + 18, ty + 26, t, 13, color[0], bold=True)
        for k, row in enumerate(wrap(tbody[i], 11.5, tgt_w - 36)[:2]):
            c.text(tx + 18, ty + 45 + k * 15, row, 11.5, MUTED)

        p1 = (sx + src_w + 4, sy + 45)
        p2 = (tx - 6, ty + row_h / 2)
        midx = sx + src_w + gap * 0.42
        c.arrow([p1, (midx, p1[1]), (midx, p2[1]), p2])
        if onotes[i]:
            c.text(midx + 6, (p1[1] + p2[1]) / 2, onotes[i], 11, MUTED)

    return _save(c, out, shot)


# ---------------------------------------------------------------- 带反馈的循环
def loop_flow(stages, title='', sub='', back_label='重试 / 反馈',
              out='out.svg', shot=None):
    """横向阶段 + 底部回流箭头（表示重试、回压、再平衡等）。"""
    stage_w, gap = 160, 52
    n = len(stages)
    pad = 40
    total_w = n * stage_w + (n - 1) * gap
    max_w = 1000
    if total_w + 2 * pad > max_w:
        k = (max_w - 2 * pad) / total_w
        stage_w = max(96, int(stage_w * k))
        gap = max(26, int(gap * k))
        total_w = n * stage_w + (n - 1) * gap
    W = _fit_width(total_w + 2 * pad)
    top = 100 if title else 55
    H = int(top + 80 + 90)

    c = Canvas(W, H)
    if title:
        c.title(title, sub or None)

    x0 = (W - total_w) / 2
    for i, s in enumerate(stages):
        x = x0 + i * (stage_w + gap)
        color = PALETTE[i % len(PALETTE)]
        c.rect(x, top, stage_w, 76, color)
        for k, row in enumerate(wrap(s, 12, stage_w - 24)[:3]):
            c.text(x + stage_w / 2, top + 30 + k * 16, row, 12,
                   color[0], "middle", k == 0)
        if i < n - 1:
            c.arrow([(x + stage_w + 5, top + 38), (x + stage_w + gap - 5, top + 38)])

    # 回流箭头：最后一个阶段底部绕回第一个阶段
    lx = x0 + (n - 1) * (stage_w + gap) + stage_w / 2
    fx = x0 + stage_w / 2
    by = top + 76 + 46
    c.arrow([(lx, top + 78), (lx, by), (fx, by), (fx, top + 80)], color=ORANGE[0])
    c.text(W / 2, by - 9, back_label, 11.5, ORANGE[0], "middle")

    return _save(c, out, shot)


# ---------------------------------------------------------------- 时间轴
def timeline(events, title='', sub='', out='out.svg', shot=None):
    """纵向时间轴。events = [(时间, 标题, 说明), ...]"""
    pad = 46
    W = _fit_width(720)
    top = 100 if title else 55
    row_h = 84
    H = int(top + len(events) * row_h + 30)

    c = Canvas(W, H)
    if title:
        c.title(title, sub or None)

    axis_x = pad + 110
    c.line(axis_x, top, axis_x, top + len(events) * row_h, LINE, 1.6)

    for i, (when, head, body) in enumerate(events):
        y = top + i * row_h
        c.text(axis_x - 18, y + 20, when, 12, MUTED, "end", True)
        c.rect(axis_x - 5, y + 13, 10, 10, BLUE, rx=5, sw=1.4)
        c.text(axis_x + 20, y + 20, head, 13, BLUE[0], bold=True)
        for k, row in enumerate(wrap(body, 11.5, W - axis_x - 60)[:3]):
            c.text(axis_x + 20, y + 40 + k * 16, row, 11.5, MUTED)

    return _save(c, out, shot)
