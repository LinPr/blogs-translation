# 认识 Grafana Labs 团队：Ivana Huckova，负责 Grafana Explore 的前端工程师

> 原文标题：Meet the Grafana Labs team: Ivana Huckova, a frontend engineer working on Grafana Explore
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-ivana-huckova-a-frontend-engineer-working-on-grafana-explore/
> 发布日期：2020-07-25

---

## 核心要点

- Ivana Huckova 是 Observability squad 的前端工程师，常驻斯洛伐克布拉迪斯拉发（CEST，GMT+2），主要精力放在 Grafana Explore 上。
- Explore 的定位是基础设施监控与事故响应：把 metrics、logs、traces 挖深，找问题根因，而不是替代 dashboard 做日常浏览。
- 她具体做过 Explore 的 query history（Grafana 7.0 的新功能之一）与 log details view（labels 与 parsed fields 面板）。
- 除 Grafana 之外，她也给 Prometheus 官方文档提交过改动。
- 她把自建监控玩到了家用场景：Home Assistant 监控室内空气与家电用电，再往上加 ESP32 + Arduino 传感器做酸面团发酵监控。

## 导读

这是 Grafana Labs 周五团队介绍系列中的一篇，形式是问答，不是技术文章。它回答的是「做 Explore 的人在想什么、这个功能为谁而做」。读完之后你能顺手拿到几条有用信息：Explore 与 dashboard 的分工在哪、Grafana 7.0 的 query history 是谁做的、以及想学可观测性可以从什么规模的自建项目入手。没有架构、没有可复制的配置，纯人物侧写。

---

随着 Grafana Labs 不断成长，我们希望你能认识那些正在打磨你所用功能的团队成员。以下是本周五团队介绍的最新一期。

## 认识 Ivana！

**姓名：** Ivana Huckova

**目前所在地／时区：** 我住在斯洛伐克的布拉迪斯拉发，当前时区是 CEST（GMT+2）。

**你在 Grafana Labs 做什么？**

我是 Observability squad 的前端工程师，大部分时间都花在 [Explore](https://grafana.com/docs/grafana/latest/features/explore/?pg=meet-the-grafana-labs-team-ivana-huckova-a-frontend-engineer-working-on-grafana-explore&plcmt=in-text) 这个功能上。给不了解的人解释一下：Explore 专注于基础设施监控与事故响应，让你可以往 metrics、logs、traces 里继续深挖，找到问题的根因。我参与过的部分包括：

- [Explore 里的查询历史（query history）](https://grafana.com/blog/2020/04/30/grafana-7.0-sneak-peek-query-history-in-explore/?pg=meet-the-grafana-labs-team-ivana-huckova-a-frontend-engineer-working-on-grafana-explore&plcmt=in-text)
- [日志详情视图（log details view）](https://grafana.com/docs/grafana/latest/features/explore/?pg=meet-the-grafana-labs-team-ivana-huckova-a-frontend-engineer-working-on-grafana-explore&plcmt=in-text#labels-and-parsed-fields)

> 💡 **译注**：Explore 和 dashboard 是两种不同的使用姿势，而不是新旧替代关系。dashboard 是「已知要看什么」，面板和查询都提前编排好、反复复用；Explore 是「还不知道问题在哪」，从零开始试查询、逐层下钻，用完即走、不保存。正因为不保存，query history 才有意义——它把「试过的查询」这条临时线索留下来，事故复盘时可以直接翻回去看当时查了什么，而不用凭记忆重写一遍 PromQL 或 LogQL。

**你为哪些开源项目做贡献？**

主要是 [Grafana](https://grafana.com/?pg=meet-the-grafana-labs-team-ivana-huckova-a-frontend-engineer-working-on-grafana-explore&plcmt=in-text) 项目。除此之外，我也给 [Prometheus](https://prometheus.io/) 的文档贡献过内容。

**你的 GitHub 和 Twitter 账号是？**

两个平台都是 @ivanahuckova（[Twitter](https://twitter.com/ivanahuckova)、[GitHub](https://github.com/ivanahuckova)）。

**空闲时间喜欢做什么？**

我们刚养了一只狗。他是一只快两岁的长须牧羊犬混血，名字叫 Kale 🥬。目前我的大部分时间都花在遛他、训练他、陪他玩，以及带他去狗公园社交。除此之外，我很喜欢徒步和滑雪（斯洛伐克的山非常漂亮）、旅行、读书和跑步（现在是带着 Kale 一起跑）。

**你最喜欢的新玩意或科技玩具是什么？**

自从加入 Grafana，我真的迷上了监控身边的世界。我用 Home Assistant 给家里搭了一套监控，用来看空气质量和家电的用电情况。上个月我又把它推进了一步：用各种传感器、一块 ESP32 开发板和 Arduino 做了一套酸面团发酵监控系统。照着我的[分步指南](https://grafana.com/blog/2020/06/17/how-to-monitor-a-sourdough-starter-with-grafana/?pg=meet-the-grafana-labs-team-ivana-huckova-a-frontend-engineer-working-on-grafana-explore&plcmt=in-text)，你也可以轻松搭一套。我现在还在琢磨一个监控植物的项目。🌱 作为这个领域的新人，我觉得用有趣的项目来学习是个很好的方式。

**有喜欢的播客吗？**

我非常喜欢听播客！跑步、遛狗、做饭、旅行的时候都在听。常听的有 [99% Invisible](https://99percentinvisible.org/episodes/)、[Masters of Scale](https://mastersofscale.com/)、[Software Engineering Daily](https://softwareengineeringdaily.com/)、[React Podcast](https://reactpodcast.simplecast.com/)、[The Daily](https://www.nytimes.com/column/the-daily) 和 [Freakonomics Radio](https://freakonomics.com/archive/)。

**最近一部一口气看完的剧？**

[Sense8](https://www.imdb.com/title/tt2431438/)，非常好看！

## 总结

- **Explore 的边界要记清**：它是排障入口，面向「不知道问题在哪」的探索；日常固定看板仍然走 dashboard，两者共用同一套数据源和查询语言。
- **query history 解决的是「探索过程不可追溯」**：Explore 不保存查询，历史记录补上了这条线索，事故复盘时能还原当时的排查路径。
- **人物访谈没有可复制的技术结论**：这里出现的版本与功能信息（query history、log details view 属 Grafana 7.x 时期）只适合当背景，不要当作当前版本的接口说明。
- **自建小项目是学可观测性的低成本路径**：从一个传感器、一块 ESP32 到 Grafana 面板，链路上该有的采集、存储、查询、可视化一个都不少，只是规模小到不会踩坑太贵。
- 一句话：这篇的价值不在技术细节，而在于让你知道 Explore 背后的人在为什么样的场景做设计。
