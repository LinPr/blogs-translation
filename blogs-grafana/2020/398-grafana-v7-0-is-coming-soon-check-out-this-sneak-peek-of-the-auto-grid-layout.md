# Grafana v7.0 即将发布：抢先看 auto grid layout

> 原文标题：Grafana v7.0 is coming soon! Check out this sneak peek of the auto grid layout
> 原文链接：https://grafana.com/blog/grafana-v7-0-is-coming-soon-check-out-this-sneak-peek-of-the-auto-grid-layout/
> 发布日期：2020-04-24

---

## 核心要点

- 下个月发布的 Grafana v7.0 会给 stat 与 gauge 面板带来 auto grid layout，这两个面板是唯一受影响的类型。
- 旧版 auto 模式本质是二选一：按面板尺寸挑「纵向堆叠」或「横向堆叠」，方向由面板哪一边更长决定。
- 7.0 的 auto 会按可用空间算出一个网格，把每个子可视化摆进格子里，尽量提高空间利用率。
- 7.0 beta 在本文发布时已可下载（`7.0.0-beta1`），正式发布与完整公告安排在 5 月的 GrafanaCONline 上。
- 同期还有另外三篇 7.0 预览：新 table panel、Explore 查询历史、panel inspector。

## 导读

这是一篇 7.0 的发布前预告，只讲一个很小的改动：stat 和 gauge 面板的 auto 布局从「挑一个堆叠方向」变成「排一个网格」。它回答的是「这两个面板在空间利用率上到底改了什么」，结论是子可视化不再被迫排成一列或一行，而是按面板实际长宽铺成网格——面板越大、值越多，收益越明显。读完你会知道 auto 模式在 7.0 前后的行为差异、这个改动的适用面板范围，以及去哪儿下 beta 版。文中的视频已挪到 YouTube，原文只剩一段文字说明，所以这篇的信息量集中在那一句机制描述上。

---

Grafana v7.0 下个月就要来了！这里先偷看一眼其中一个新功能：auto grid layout（自动网格布局）。

*（编者注：感谢反馈，我们已经把视频挪到 YouTube 上了。）*

这个 7.0 的新功能针对的是 gauge 和 stat 面板。以前 stat 和 gauge 只支持横向或纵向堆叠：auto 布局模式只是根据面板尺寸来选择纵向还是横向堆叠（哪一边更长就选哪个方向）。但在 7.0 里，这两个面板的 auto 布局将支持动态网格布局——Grafana 会尝试优化空间利用，把每个子可视化摆进一个网格里。

看看我们其他的 7.0 预览：

- [新的 table panel](https://grafana.com/blog/2020/04/28/grafana-7.0-sneak-peek-new-table-panel-for-dashboards/?pg=grafana-v7-0-is-coming-soon-check-out-this-sneak-peek-of-the-auto-grid-layout&plcmt=in-text)
- [Explore 里的查询历史](https://grafana.com/blog/2020/04/30/grafana-7.0-sneak-peek-query-history-in-explore/?pg=grafana-v7-0-is-coming-soon-check-out-this-sneak-peek-of-the-auto-grid-layout&plcmt=in-text)
- [panel inspector](https://grafana.com/blog/2020/05/11/grafana-7.0-sneak-peek-panel-inspector-lets-you-get-raw-data-and-download-as-csv/?pg=grafana-v7-0-is-coming-soon-check-out-this-sneak-peek-of-the-auto-grid-layout&plcmt=in-text)

7.0 beta 现在就能用了！[点这里下载](https://grafana.com/grafana/download/7.0.0-beta1?pg=grafana-v7-0-is-coming-soon-check-out-this-sneak-peek-of-the-auto-grid-layout&plcmt=in-text)。

随着 7.0 在 GrafanaCONline 期间正式发布，我们还会公布更多消息。想收到更新、以及如何收看我们 GrafanaCONline 直播演讲的说明，请在[这里](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafana-v7-0-is-coming-soon-check-out-this-sneak-peek-of-the-auto-grid-layout&plcmt=in-text)注册。

> 💡 **译注**：为什么 auto 布局要做到「网格」才有意义？因为 stat 和 gauge 是「一图多值」型面板——一个面板里常常按 series 或按字段重复出十几个小 `stat`/`gauge`。旧逻辑只有堆叠方向这一个自由度，于是当面板被拉成很宽的时候，横向堆叠会让每个小图都变得细长、高度被白白浪费；而纵向堆叠在窄高面板里同样会浪费宽度。网格化的关键在于把「列数」也变成一个由面板尺寸推导出的量，让子可视化的宽高比尽量贴合面板的宽高比。这也解释了为什么这个改动只提 stat / gauge：它们是唯一「按数量重复子可视化」的面板类型，别的面板没有这个问题。

---

## 总结

- **改动范围明确且克制**：只有 stat 和 gauge 两个面板的 auto 模式变了，其他面板与其他布局模式（横向/纵向堆叠）的行为不变，升级后不会出现全局的排版漂移。
- **收益与「一图多值」的数量成正比**：面板里 series 或字段越少，网格与堆叠的差别越小；只有在重复出十几个小图、且面板尺寸不接近正方形时，空间利用率的提升才看得出来。
- **auto 的含义变了，要理解成「黑盒」**：7.0 之后 auto 的输出依赖面板的实时尺寸，同一份 dashboard JSON 在不同屏幕分辨率下可能排出不同网格；如果需要稳定版式，仍应显式选择堆叠方向。
- **这是预告而非发布说明**：文中没有给出具体发布日期与完整变更清单，7.0 的正式公告在 GrafanaCONline 期间发布；把这篇当作功能预期而非升级依据。
- 一句话：auto 从「选方向」升级为「算网格」，改动很小，但正好修掉了 stat/gauge 在宽面板上长期存在的空间浪费。
