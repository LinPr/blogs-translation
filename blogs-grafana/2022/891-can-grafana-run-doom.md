# Grafana 能跑 Doom 吗？

> 原文标题：Can Grafana run Doom?
> 原文链接：https://grafana.com/blog/can-grafana-run-doom/
> 发布日期：2022-04-01

---

## 核心要点

- 答案是能：三位 Cloud Engineering 工程师把 Doom 编译成 WebAssembly，用 Grafana Live 推流、用时间序列面板渲染，做出了「Doomfana」。
- 最终方案是 WASM 而非服务端 WebSocket：后者虽能跑到 640x400 @ 35 fps，但要写大量 C 代码，导出游戏统计还得再写一个 C 的 HTTP exporter。
- 半分辨率模式（100x160）下就有 **256 条活跃时间序列**、**约 1.6 万个数据点**，以约 **30 fps** 渲染——一条序列对应一种颜色。
- 走 WASM 的关键技巧是：WebGL 画进 canvas 后逐像素读出、把像素值直接当 metrics，再给 Doom 加 hook 回调 JS 暴露 health 等数据。
- 调优实时流式面板的五条经验：字段列表保持不变只更新值、固定长度数组按索引赋值而非 `Array.push`、显式指定 Y 轴 min/max、在 `requestAnimationFrame` 里推帧、Chrome 要开 canvas 2D 进程外光栅化。
- 项目产出的真实收益是 Grafana Live 的压测结论与面板性能优化经验，代码已开源在 `grafana/doom-datasource`。

## 导读

这是一篇把「能不能」变成「怎么做」的 hackathon 复盘。起点是一次公司内部活动上的玩笑式提问——既然有人能用 Grafana 和 Prometheus 做 Rickroll，那 Grafana 能不能跑 Doom？三位工程师比较了服务端 WebSocket 与浏览器端 WebAssembly 两条路，最终选了后者：把 Doom 编译成 WASM、用 WebGL 渲染、逐像素读出成时间序列，再借 Grafana Live 推流、用时间序列面板把点阵画出来。文章后半段是这次折腾意外换来的干货——五条流式面板性能调优经验，对任何做实时看板的人都有用。

---

> 更新：这篇博客发布后的 24 小时里反响热烈，Doomfana 背后的 Grafana Labs 团队已经把[代码公开](https://github.com/grafana/doom-datasource)，下面的信息也已同步更新。祝猎魔愉快！

像所有好项目一样，这一切始于 Rick Astley。

我们看到了[如何用 Grafana 整蛊朋友](https://grafana.com/blog/2021/07/30/how-to-use-grafana-and-prometheus-to-rickroll-your-friends-or-enemies/?pg=blog&plcmt=body-txt)这个项目——一个看似无害的超链接，点开却是用 Prometheus 和 Grafana 渲染出来的 Astley 经典名曲《Never Gonna Give You Up》MV——于是问题来了：Grafana 能跑 Doom 吗？

三月，Grafana Labs 全公司范围的 hackathon 临近，我们三个人决定，为什么不接这个挑战？这个问题的答案几乎适用于任何技术设备或平台；我们可以把时间序列推流压到极限；还能顺便试试实时流式数据源。

现在，在 [Doom 64](https://doom.fandom.com/wiki/Doom_64) 发布 25 周年之际，我们可以很高兴地说：[Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 不仅能查询、可视化、告警并理解你存在任何地方的数据——借助时间序列面板和 Grafana Live 流式能力，我们还可以自豪地宣布：Grafana 也能跑 Doom！

想试试的话，可以玩[全分辨率](https://play.grafana.org/d/pcRk_9Lnz/doom-full-resolution)或[半分辨率](https://play.grafana.org/d/ePolu9Lnk/doom-half-resolution)的「Doomfana」。代码在我们的 [GitHub 仓库](https://github.com/grafana/doom-datasource)里。

## 认识一下 Doom 玩家

| 姓名 | 职位 | 所在地 | Hackathon 武器 |
|------|------|--------|----------------|
| Bogdan Matei | Software Engineer, Cloud Engineering | 罗马尼亚 | C-hainsaw——所有事情自己搞定 |
| Kostas Pelelis | Software Engineer, Cloud Engineering | 希腊 | WebRockets——会放烟花的 WebSocket |
| Domas Lapinskas | Software Engineer, Cloud Engineering | 立陶宛 | BSG 9000，即「Big Streaming Gun」——一枪打穿那些~~怪物~~指标 |

## MAP03：主工程

要跑 Doom，有两条路：要么在服务端运行、通过 WebSocket 把数据发给客户端；要么用 [Doom WASM](https://github.com/cloudflare/doom-wasm) 在浏览器里跑 Doom，再从浏览器里取数据。下面是两个方案的优劣对比。

![两条路线的取舍：WebSockets 方案要把原生 Doom 跑在服务端、用大量 C 代码把帧搬给客户端；WebAssembly 方案把 Doom 编译进浏览器，像素本身就能直接变成 metrics。](/images/posts/grafana/891-can-grafana-run-doom/01-two-routes.svg)

### WebSockets

- 这个实现需要大量 C 代码，才能把帧安全地传输给 WebSocket 客户端。经过一些优化，我们可以以 640x400 @ 35 fps 的规格推流。
- 想把游戏内统计从 Prometheus 导出，需要再写一个 C 的 HTTP exporter，相当麻烦。

### WebAssembly

- 这条路上，我们用 Emscripten 把 Doom 编译成 WebAssembly（WASM），用 WebGL 把画面画进 canvas 元素，逐像素捕获输出，再把它暴露成 metrics。
- 改用 SDL 这个 C 库来捕获输出、而不是用 canvas，结果会内存溢出（OOM），因为 WASM 的内存限制相当严格。
- 为了暴露 health 等信息，我们给 Doom 加了一个特殊的 hook，让它调用一个 JS 函数，由这个函数接收数据并暴露成 metrics。

最终，我们选了 WebAssembly 这条路。

## MAP08：最终产出

你现在就可以玩[全分辨率](https://play.grafana.org/d/pcRk_9Lnz/doom-full-resolution)或[半分辨率](https://play.grafana.org/d/ePolu9Lnk/doom-half-resolution)的「Doomfana」。单是半分辨率模式（100x160），就有 256 条活跃时间序列（一种颜色一条）和 1.6 万个数据点，以约 30 帧每秒渲染。

![Doomfana 的数据通路：WASM 里的 Doom 用 WebGL 画进 canvas，像素被逐颗读出、映射成时间序列上的点，再经 Grafana Live 推给面板，由面板按点渲染回画面。](/images/posts/grafana/891-can-grafana-run-doom/02-data-path.svg)

*上图：Doom 跑在 Grafana 主图表可视化里，使用 256 条活跃时间序列，流式数据以点阵形式呈现。*

在做这个项目的过程中，我们学到了几条优化实时流式时间序列面板性能的好技巧：

- 让字段列表保持不变，只更新值。改动字段本身只会触发代价高昂的配置更新。
- 组装 data frame 时，先初始化固定长度的数组、再按下标赋值，比用 `Array.push` 更快。
- 显式设置 Y 轴的 min 和 max，而不是让 Grafana 自己决定。这是我们在 hackathon 期间找到的性能改进之一。
- 在 `window.requestAnimationFrame` 的 tick 上推送新帧。
- 如果用 Chrome，请确认开启了「Canvas 2d out of process rasterization」，可在 `chrome://gpu` 查看。

任务还没有结束！我们还有很多想实现的改进：把 Doom 的全部统计数据搬进 Grafana 面板、提高帧率、修掉一些小的图形瑕疵、用新的 [heatmap 面板](https://grafana.com/docs/grafana/latest/visualizations/heatmap/?pg=blog&plcmt=body-txt)作为时间序列面板的替代方案，以及更多。

我们已经在考虑给 Doomfana 加入更多内容（原文写作 "more starts"）、录制功能和其他很酷的能力；最近 [Grafana Mimir 的消息](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=blog&plcmt=body-txt)只会帮我们更快做到这些。

> 💡 **译注**：为什么「像素当 metrics」这个看似取巧的做法值得认真对待？因为 Grafana 的渲染管线本来就不关心一条时间序列代表的是 CPU 使用率还是一个像素——只要数据是「时间戳 + 值」的流，它就能画。Doomfana 的真正意义不是让游戏跑起来，而是把 Grafana Live 的推流通道和面板渲染路径当成一个高频、低压力的压测靶：30 fps × 256 条序列意味着每秒近 8000 次数据点写入，这比真实监控场景严苛得多，暴露出来的瓶颈（字段重建、Y 轴自动计算、数组 push）在常规看板上同样存在，只是不易察觉。

## MAP27：游乐场

[Grafana Labs 的 hackathon](https://grafana.com/blog/2022/01/14/all-about-the-grafana-labs-hackathon-2.0/?pg=blog&plcmt=body-txt)本身就是这个项目里最棒的部分。它让我们可以专注于一件未必与工作直接相关的事，结果我们发现了几个可以落地到 Grafana 的改进点，玩得很开心，也试了一些平时不会主动使用的技术。顺带说一句，[Grafana 的实时流式功能](https://grafana.com/docs/grafana/latest/live/?pg=blog&plcmt=body-txt)真的很赞！

分享 Doomfana 之后，我们看到了很多让我们会心一笑的反应；但最让我们感觉良好的一条，出现在一次演示中——另一个团队的同事评论说：「这才是真正的 hackathon 项目。」

*如果你想玩点酷技术、顺便享受乐趣，并参加 Grafana Labs 的 hackathon，我们正在招人！访问[招聘页面](https://grafana.com/about/careers/?pg=blog&plcmt=body-txt)，看看怎么成为正式的 Grafanista。*

## 总结

- **可行性来自「换个表示」**：Doom 本身没变，变的是它的输出被表示成时间序列——一旦数据变成「时间戳 + 值」，Grafana 的面板就能画它。
- **技术选型由成本决定**：服务端 WebSocket 方案性能数字更漂亮，但需要大量 C 代码，还要额外写 exporter；WASM 方案让像素天然成为 metrics，工程量小得多。
- **WASM 的坑在内存**：用 SDL 抓输出会 OOM，这是 WASM 内存限制导致的，所以只能走 canvas + WebGL 这条更「浏览器原生」的路径。
- **性能优化的五条经验可以迁移**：字段列表稳定、预分配数组、显式 Y 轴范围、按帧推数据、开启进程外光栅化——对任何做实时看板的人都适用。
- **边界要清楚**：这是 hackathon 产物，画面有图形瑕疵、帧率还有提升空间，Doom 的统计数据也还没全部搬进面板。
- **真正的产出是压测结论**：每秒近 8000 个数据点的写入压力，反过来验证了 Grafana Live 与时间序列面板在极端场景下的行为。
