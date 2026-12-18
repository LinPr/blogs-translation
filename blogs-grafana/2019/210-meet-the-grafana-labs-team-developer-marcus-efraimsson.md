# 认识 Grafana Labs 团队：开发者 Marcus Efraimsson

> 原文标题：Meet the Grafana Labs Team: Developer Marcus Efraimsson
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-developer-marcus-efraimsson/
> 发布日期：2019-06-22

---

## 核心要点

- Marcus Efraimsson 是 Grafana Labs 的开发者，自称「多面手」：主攻后端，但也会时不时去前端「搞点破坏」。
- 他当时的一项主要工作是把 [Explore](https://grafana.com/docs/features/explore/) 的**日志可视化做成与数据源无关**——当时只支持 [Loki](https://grafana.com/docs/features/datasources/loki/)，InfluxDB 和 Elasticsearch 都在路上。
- 另一个他在意的方向是**贡献流程与规范**：让外部人知道怎么参与、怎么给 Grafana 提贡献。
- 他住在瑞典斯德哥尔摩（CEST），GitHub 上是 [marefr](https://github.com/marefr)，Twitter 上是 [@mefraimsson](https://twitter.com/mefraimsson)。
- 技术上有个时代印记：他在写 Go 之前是坚定的 spaces 派，之后的态度变成「只要大家用同一套约定就行」。

## 导读

这是 Grafana Labs 团队介绍系列里的一篇短访谈，信息不多，但恰好点到了 Grafana 历史上一次重要的架构转向：Explore 的日志可视化从「只认 Loki」走向「数据源无关」。今天在 Explore 里同时看 Loki、Elasticsearch、InfluxDB 的日志是理所当然的事，而在 2019 年年中这还是一个正在进行的重构。读完这篇，你能拿到的是这次转向的时间点和动机，以及一位后端开发者为什么会把「贡献流程」也当成产品工作来做。

---

随着 Grafana Labs 不断壮大，我们希望你能认识那些正在打造你所用功能的团队成员。以下是本周的团队介绍。

## 认识 Marcus！

**姓名：** Marcus Efraimsson（Grafana Labs Developer）

**当前所在地/时区：** 我在瑞典斯德哥尔摩（CEST）。

**你在 Grafana Labs 做什么？** 我算是多面手，做很多不同的事。主要关注后端，但也会时不时去前端搞点破坏。:)

**你参与哪些开源项目？** [Grafana](https://github.com/grafana/grafana)。我目前在做的一件事，是让 [Explore](https://grafana.com/docs/features/explore/) 的日志可视化更「数据源无关」，这样 Grafana 基本上能支持任何数据源的日志可视化。目前只支持 [Loki](https://grafana.com/docs/features/datasources/loki/)，但 InfluxDB 和 Elasticsearch 都在路上。另一件我很在意的事，是改进「一个人如何参与并贡献 Grafana 项目」的流程与规范。

**你的 GitHub 和 Twitter 账号？** GitHub 上是 [marefr](https://github.com/marefr)，Twitter 上是 [@mefraimsson](https://twitter.com/mefraimsson)。

**空闲时间你喜欢做什么？** 和朋友、家人待在一起。喜欢旅行，爱那种配着青绿色海水的沙滩。我也看很多体育比赛和电视剧。

**你最喜欢的新玩意儿或科技玩具是什么？** 我不太会把它叫作 gadget，不过我最近给自己弄了一张挺巧妙的、可折叠又能调高度的[小桌子](http://www.thefreedesk.com/product/freedesk-desk-riser-lite/)，正好塞进我那紧凑的客厅兼家庭办公室。

**你最近刷完的剧是什么？**《Follow the Money》第三季（丹麦原名 *Bedrag*）。强烈推荐全部三季。

**空格还是 tab？** 在开始用 Go 写代码之前，我是彻头彻尾的 spaces 派。现在的话，只要大家都遵循同一套约定，其实无所谓。

**你是《权力的游戏》里的哪个角色？** Jack Bauer。:)

> 💡 **译注**：把「Explore 的日志可视化做成数据源无关」这句话放回 2019 年年中，能看出它其实是一次架构解耦。此前 Explore 的日志视图和 Loki 的查询模型绑得较紧（LogQL 返回的流标签、时间戳、行内容结构），而 Elasticsearch 的文档模型、InfluxDB 的 measurement/tag 模型都不一样。要让同一套日志面板服务多个数据源，中间就必须抽出一层统一的数据帧（DataFrame）表示——这也是 Grafana 后来在 7.0 前后大力推行 DataFrame 的起点。顺带解释了 Marcus 为什么同时在意「贡献流程」：数据源插件大多由社区写，插件作者要能自己接上日志视图，这件事才可能规模化。

## 总结

- 这篇短访谈的核心信息只有一个：2019 年年中，Explore 的日志视图正在从 Loki 专用走向数据源无关。
- 当时的状态是「只支持 Loki，InfluxDB 与 Elasticsearch 在路上」，说明这次重构是渐进的，而非一次性切换。
- 一位后端开发者把「贡献规范」列为重点，反映了插件生态对 Grafana 的重要性：插件作者能否自助接入，决定了功能覆盖面。
- 「spaces 派转向无所谓」这个小回答是 Go 社区的缩影——gofmt 统一格式之后，风格之争变成了非问题。
- 系列问卷的信息密度有限，但把同一系列的多篇放在一起读，能拼出 2019 年 Grafana 的产品重心：Loki 生态、Explore、以及插件体系。
