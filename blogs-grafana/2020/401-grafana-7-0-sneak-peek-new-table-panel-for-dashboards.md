# Grafana 7.0 抢先看：面向 dashboard 的全新 table panel

> 原文标题：Grafana 7.0 sneak peek: New table panel for dashboards
> 原文链接：https://grafana.com/blog/grafana-7-0-sneak-peek-new-table-panel-for-dashboards/
> 发布日期：2020-04-29

---

## 核心要点

- Grafana v7.0 于 2020 年 5 月发布，其中 table panel 被完全重写，用来结掉老 panel 积攒多年的功能请求。
- 新 panel 最关键的突破是「单元格里可以放别的可视化」：按列配置 cell style，就能把数值渲染成 bar gauge。
- 这一能力建立在 7.0 的新 panel 架构与 style override 系统之上，后续同类单元格（sparkline、image、bar graph）属于加样式而非改架构。
- 7.0 beta 已可下载（`7.0.0-beta1`）；正式版会在 GrafanaCONline 期间公布。
- 同期 7.0 的另外三个预览是 auto grid layout、Explore 的 query history、panel inspector。

## 导读

这是一篇产品功能预告，回答的是「Grafana 7.0 的 table panel 到底改了什么、为什么值得等」。结论不在「界面更好看」，而在架构层面的解耦：老 table panel 用多年时间攒下一堆彼此冲突的功能请求，新 panel 换了一套渲染与样式覆盖的模型，于是「单元格内嵌其他可视化」从不可能变成只差一个 cell style 配置。读完你会知道 7.0 表格能力的边界（首发只有 bar gauge 一类单元格样式）、beta 的获取方式，以及它还配套了哪些同期变化。

---

Grafana v7.0 下个月就要来了！这里先剧透其中一个特性：一个全新的 table panel。现在这个（旧的）table panel 这些年攒下了大量功能请求，我们很高兴终于能在 7.0 里用新 table panel 把它们中的许多条一次性结掉。

这个 panel 能做的众多新事情之一，是把其他可视化塞进单元格里。例如，你可以（按列）配置 cell style，把数值渲染成 bar gauge。下面的视频展示了实际效果。

借助新的 panel 架构和 style override 系统，我们以后可以很方便地加入更多单元格展示样式——比如表格单元格里的 sparkline、图片和柱状图。

> 💡 **译注**：这里的重点不是「表格能画进度条」，而是渲染职责被下移到了单元格。旧 table panel 的渲染路径是面板级的一整条：取数 → 转成文本 → 整表绘制，任何「某个单元格想要不同表现」的需求都得改面板代码；7.0 把样式变成按列可覆盖的配置项，单元格拿到的值可以直接交给另一个可视化的渲染器。所以后面加 sparkline、图片时才不用再动架构——它们只是 style override 里多一个选项。这也解释了为什么首发只给 bar gauge：真正稀缺的不是样式本身，而是让人相信这套 override 模型能承载任意样式。

看看我们 7.0 的其他预览：

- [auto grid layout](https://grafana.com/blog/2020/04/23/grafana-v7.0-is-coming-soon-check-out-this-sneak-peek-of-the-auto-grid-layout/?pg=grafana-7-0-sneak-peek-new-table-panel-for-dashboards&plcmt=in-text)
- [Explore 里的 query history](https://grafana.com/blog/2020/04/30/grafana-7.0-sneak-peek-query-history-in-explore/?pg=grafana-7-0-sneak-peek-new-table-panel-for-dashboards&plcmt=in-text)
- [panel inspector](https://grafana.com/blog/2020/05/11/grafana-7.0-sneak-peek-panel-inspector-lets-you-get-raw-data-and-download-as-csv/?pg=grafana-7-0-sneak-peek-new-table-panel-for-dashboards&plcmt=in-text)

7.0 beta 现在就可用了！[点这里下载](https://grafana.com/grafana/download/7.0.0-beta1?pg=grafana-7-0-sneak-peek-new-table-panel-for-dashboards&plcmt=in-text)。

随着 7.0 正式发布临近（就在 GrafanaCONline 期间），我们会发布更多公告。想收到更新、以及如何收看 GrafanaCONline 直播演讲的信息，请[在这里注册](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafana-7-0-sneak-peek-new-table-panel-for-dashboards&plcmt=in-text)。

---

## 总结

- **7.0 的 table panel 是重写而非改版**：它承载的是「结掉多年功能请求」这个目标，所以行为与配置方式都会与旧 panel 不同，升级时不要假设旧 dashboard 的表格原样照搬。
- **单元格内嵌可视化是架构能力，不是单个样式**：理解成「按列配置 cell style」比记住「能画 bar gauge」更有用，因为后续 sparkline、图片走的是同一条路。
- **首发能力克制**：7.0 里能确认的单元格样式是 bar gauge，其余（sparkline、image、bar graph）当时只是规划方向，别当成已交付功能。
- **beta 不等于稳定**：`7.0.0-beta1` 面向尝鲜与验证，生产集群应等正式版。
- 一句话：这是一篇告诉你「7.0 表格为什么值得重写」的预告，而不是使用手册。
