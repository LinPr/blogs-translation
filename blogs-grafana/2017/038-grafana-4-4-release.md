# Grafana 4.4 发布

> 原文标题：Grafana 4.4 Release
> 原文链接：https://grafana.com/blog/grafana-4-4-release/
> 发布日期：2017-07-05

---

## 核心要点

- v4.4 的主打功能是 **Dashboard History**（Dashboard 历史版本），由 Grafana Labs 与 **Walmart Labs** 联合开发，后者贡献了主要代码。
- 每次保存 dashboard 都会把当前内容留作一个历史版本，任意两个版本可对比，也可以把旧版本恢复回来。
- diff 提供两档视图：一段文本摘要，以及更细的 JSON 级 diff。
- 同版本还带了一批数据源与面板改进：Elasticsearch filter aggregation label、Sensu 的 source/handler 选项、CSV 导出时间格式可配置、Table 面板支持保留缩进与格式。
- 新增 **DingDing**（钉钉）告警通知通道。
- 修复 Graph 面板在直方图模式下遇到负值时的 bug。

## 导读

这是一篇 v4.4 的发布公告，回答的是「这个版本值不值得升级」。结论很明确：真正的增量只有一件事——dashboard 开始有版本历史了，而且这个功能是 Walmart Labs 贡献的。它把「谁把面板改坏了」这类问题从口头追责变成了可对比、可回滚的流程：保存即留档，任意版本可 diff，旧版本可一键恢复。剩下的改动都是 changelog 级别的补丁与数据源小增强，没有第二个大功能。读完你会知道 Dashboard History 的边界在哪、diff 到底比的是什么，以及这一版还顺手修了哪些坑。

---

Grafana v4.4 现在[可以下载](https://grafana.com/grafana/download?pg=grafana-4-4-release&plcmt=in-text)了。

## 发布亮点

这个版本最主要的亮点是新的 [Dashboard History 功能](https://grafana.com/docs/reference/dashboard_history/?pg=grafana-4-4-release&plcmt=in-text)，它由 **Walmart Labs** 与我们联合开发。非常感谢他们这项巨大的贡献！

## Dashboard History

这个功能给 dashboard 引入了版本控制。每次保存 dashboard 时，都会把 dashboard 的一份副本存为一个历史版本。一个 dashboard 版本可以与其他版本对比，之前的版本也可以被恢复。

diff 功能既提供对比结果的文本摘要，也提供更详细的 JSON diff。

## Changelog 中的其他亮点

增强：

- **Elasticsearch**：新增 filter aggregation label [#8420](https://github.com/grafana/grafana/pull/8420)，感谢 [@tianzk](https://github.com/tianzk)
- **Sensu**：新增 source 与 handler 选项 [#8405](https://github.com/grafana/grafana/pull/8405)，感谢 [@joemiller](https://github.com/joemiller)
- **CSV**：CSV 导出的日期时间格式可配置 [#8058](https://github.com/grafana/grafana/issues/8058)，感谢 [@cederigo](https://github.com/cederigo)
- **Table 面板**：新增一种列样式，可保留原有的格式与缩进（类似 `pre` 标签）[#6617](https://github.com/grafana/grafana/issues/6617)
- **DingDing**：新增钉钉告警通知器 [#8473](https://github.com/grafana/grafana/pull/8473)，感谢 [@jiamliang](https://github.com/jiamliang)

小幅增强

- **Elasticsearch**：`raw_document` 增加结果集大小选项 [#3426](https://github.com/grafana/grafana/issues/3426)[#8527](https://github.com/grafana/grafana/pull/8527)，感谢 [@mk-dhia](https://github.com/mk-dhia)

Bug 修复：

- **Graph**：修复直方图模式下负值的 bug [#8628](https://github.com/grafana/grafana/issues/8628)

更多增强与修复见 [Changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 下载

下载链接与安装说明都在 [v4.4 下载页](https://grafana.com/grafana/download?pg=grafana-4-4-release&plcmt=in-text)。

## 致谢

非常感谢所有通过提交 PR、报告 bug、在[社区站点](https://community.grafana.com/?pg=grafana-4-4-release&plcmt=in-text)帮忙以及提供反馈来参与贡献的 Grafana 用户！

> 💡 **译注**：Dashboard History 的思路是把 git 的「保存即快照」搬到 dashboard 上，但粒度不同——它不是文件版本控制，而是每次在 Grafana UI 里点保存就落一版，版本号存在 Grafana 自己的数据库里，因此不会产生分支、合并这类概念，也不解决多人同时编辑同一面板的冲突。真正让它有用的是 diff 的两档视图：文本摘要让运维能快速看出「哪一行改了」，JSON diff 则对应 dashboard 的本质——它就是一个 JSON 文档，面板、查询、单位、阈值全是字段，文本摘要看不清的改动（比如某个阈值从 80 改成 90）在 JSON 层一目了然。所以这一版之后，把面板改坏的正确做法是恢复旧版本，而不是靠印象手工改回去。

![Dashboard History 的流转：每次保存把当前内容留成一个版本，任意两版可做文本/JSON diff，旧版本可恢复回去。](/images/posts/grafana/038-grafana-4-4-release/01-dashboard-history.svg)

---

## 总结

- **v4.4 只押了一个功能**：Dashboard History 是唯一的重大特性，其余全是 changelog 级的补丁与数据源增强，升级决策应该围绕它来做。
- **版本控制针对的是 dashboard 定义，不是数据**：保存留下的是面板结构的快照，可以对比和回滚；它不记录查询结果，也解决不了并发编辑冲突。
- **diff 的价值在 JSON 那一档**：文本摘要适合快速定位改动位置，真正精确到字段（阈值、单位、查询表达式）的比对要看 JSON diff。
- **顺带值得关注的修复**：Graph 面板直方图模式下的负值 bug（#8628）会直接影响展示正确性，用到该模式的环境应尽快升级。
- **生态在补齐边界**：钉钉通知、Sensu 的 source/handler、CSV 时间格式可配置、Table 保留缩进——都是从「中国区告警落地」「导出数据给下游」这些真实使用场景倒推出来的小改动。
- 一句话：这一版让 dashboard 从「改了就没了」变成「改坏了能退回去」，是 Grafana 走向团队协作的一次基础设施升级。
