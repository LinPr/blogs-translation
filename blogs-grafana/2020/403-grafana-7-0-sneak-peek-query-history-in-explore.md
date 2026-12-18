# Grafana 7.0 抢先看：Explore 中的查询历史

> 原文标题：Grafana 7.0 sneak peek: Query history in Explore
> 原文链接：https://grafana.com/blog/grafana-7-0-sneak-peek-query-history-in-explore/
> 发布日期：2020-05-01

---

## 核心要点

- Grafana v7.0 将于下月发布，本次预告的功能是 Explore 里的 query history（查询历史）。
- 历史里的每一条查询都可执行五个动作：重新运行、新建或编辑注释、复制查询、复制带该查询的 URL、收藏。
- 被收藏的查询会汇总到独立的 Starred tab，作用是不必重新敲一遍就能复用常用查询。
- 7.0 beta 已经可以下载（`7.0.0-beta1`），正式版会在 GrafanaCONline 期间发布。
- 同一批 7.0 预览还包括 auto grid layout、全新的 table panel 和 panel inspector。

## 导读

这是 Grafana 7.0 的功能预告里最短的一篇，回答的问题是「Explore 里那条刚写完就丢的查询，能不能留下来」。结论是能：7.0 给 Explore 加了查询历史，而且不只是「记住 SQL」，还把注释、URL 分享和收藏一起做进了同一个列表。读完你会知道这五个动作分别对应什么使用场景、Starred tab 解决的是哪一类重复劳动，以及 7.0 还有什么同期变化。它不需要架构图——这是功能清单，不是机制说明。

---

Grafana v7.0 下个月就要来了！这里先剧透其中一个特性：Explore 里的查询历史（query history）。

查询历史让你能看到自己查询的过往记录。对每一条单独的查询，你可以：

- 执行查询。
- 新建和/或编辑注释。
- 把查询复制到剪贴板。
- 把带该查询的 URL 链接复制到剪贴板。
- 收藏该查询。

在 Query history tab 里被收藏过的查询，都会显示在 Starred tab 中。这样你就能更快地拿到自己常用的查询，也能直接复用它们，而不必从头再敲一遍。

> 💡 **译注**：Explore 和 dashboard 的根本区别在于「不持久化」——它是排障时临时探索的界面，查询写完不落盘，页面一关就没了，想复现只能凭记忆重敲。query history 补的正是这块空白：它把「我刚才试过什么」变成一个可回溯的列表，而注释字段的意义在于让「这条查询为什么这么写」跟着查询本身走，而不是散落在 Slack 聊天记录里。收藏（star）则更进一步，把一次性的调试查询提升为可复用资产——在把查询固化成一个 dashboard panel 之前，这是唯一能跨会话保留查询意图的手段，也是后来「把调试查询沉淀成正式面板」这条工作流的起点。

看看我们 7.0 的其他预览：

- [auto grid layout](https://grafana.com/blog/2020/04/23/grafana-v7.0-is-coming-soon-check-out-this-sneak-peek-of-the-auto-grid-layout/?pg=grafana-7-0-sneak-peek-query-history-in-explore&plcmt=in-text)
- [全新的 table panel](https://grafana.com/blog/2020/04/28/grafana-7.0-sneak-peek-new-table-panel-for-dashboards/?pg=grafana-7-0-sneak-peek-query-history-in-explore&plcmt=in-text)
- [panel inspector](https://grafana.com/blog/2020/05/11/grafana-7.0-sneak-peek-panel-inspector-lets-you-get-raw-data-and-download-as-csv/?pg=grafana-7-0-sneak-peek-query-history-in-explore&plcmt=in-text)

7.0 beta 现在就可用了！[点这里下载](https://grafana.com/grafana/download/7.0.0-beta1?pg=grafana-7-0-sneak-peek-query-history-in-explore&plcmt=in-text)。

随着 7.0 正式发布临近（就在 GrafanaCONline 期间），我们会发布更多公告。想收到更新、以及如何收看 GrafanaCONline 直播演讲的信息，请[在这里注册](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafana-7-0-sneak-peek-query-history-in-explore&plcmt=in-text)。

---

## 总结

- **这个功能的定位是「补 Explore 的短板」，不是加新查询能力**：它不改变你能查什么，只改变你查过的东西还剩不剩得下。
- **五个动作对应五种场景**：重跑用于验证结果是否稳定，注释用于记录意图，复制查询用于搬到别处，复制 URL 用于把某次具体的查询结果发给同事，收藏用于沉淀常用查询。
- **Starred tab 是复用的入口**：真正省时间的是「不用重敲」，所以收藏的对象应该是那几条你每天都会用到的排障查询，而不是一次性查询。
- **别把 beta 当正式版**：`7.0.0-beta1` 仅适合验证；正式版要等 GrafanaCONline 期间的发布。
- 一句话：这是一条功能预告，价值在于让你意识到「Explore 里写的查询从此不用再靠记忆复现」。
