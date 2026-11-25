# 认识 Grafana Labs 团队：Florian Boucault！

> 原文标题：Meet the Grafana Labs Team: Florian Boucault!
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-florian-boucault/
> 发布日期：2020-02-15

---

## 核心要点

- Florian Boucault 是 Grafana Labs 的软件工程师，住在巴黎（UTC+1），日常工作以 Golang 为主，只写少量 Python 和 shell 脚本。
- 他所在的团队负责运维客户在用的、与 Graphite 兼容的 Metrictank 集群，工作横跨 SRE、内部自动化工具和 Metrictank 本身的改进。
- 团队的两个硬指标是可靠性与性能：低延迟换更好的用户体验，更少内存换更低的成本。
- 他近期的主要精力花在「如何在多个 Metrictank 集群之间搬运数据」上。
- 他是 Metrictank 项目的长期贡献者，GitHub 账号 `fkaleo`，Twitter 账号 `@FlorianKaleo`。

## 导读

这是 Grafana Labs 周五团队介绍系列的一篇，用固定问卷的形式介绍工程师 Florian Boucault。它没有讲任何产品特性，价值在于透露了一个不太被外界注意的角色的真实工作内容：给客户跑一套 Graphite 兼容的 Metrictank 集群，同时兼顾 SRE、内部工具和上游代码。读完之后你会大致了解 2020 年前后 Grafana Labs 里「托管时序数据库」这类岗位在做什么、用什么语言、以什么为优化目标，也能看到 Metrictank 当时在 Grafana 产品版图里的位置。

---

随着 Grafana Labs 不断壮大，我们希望你能认识一下那些正在打磨你所用产品的团队成员。以下是本期周五团队介绍。

## 认识 Florian！

**姓名：** Florian Boucault

**目前所在地/时区：** 我住在法国巴黎（UTC+1）。

**你在 Grafana Labs 做什么？**

在 Grafana Labs 的日常里，我所在的团队负责运行我们提供给客户使用的、与 Graphite 兼容的 Metrictank 集群。这既包含 SRE 的工作，也要维护我们的内部自动化工具，同时还要改进 Metrictank 本身。写代码的话，我的日子大部分花在 Golang 上，只有一点点 Python 和 shell 脚本。我们的主要目标是可靠性和性能：用低延迟换更好的用户体验，用更少的内存换更低的成本。

> 💡 **译注**：Metrictank 是 Grafana Labs 自研的时序数据库，用的是 Graphite 那套数据模型的超集，对外提供 Graphite 兼容的查询与写入接口。所以「Graphite 兼容」不是一句形容词，而是意味着客户原有的 dashboard、采集器和查询语句可以原样搬过来，不必改一行配置。这也解释了为什么这个岗位要同时做 SRE 和改代码：托管服务的稳定性上限，往往取决于你能不能直接改上游存储引擎。

**你参与哪些开源项目？**

我大部分时间都用在给 [Metrictank](https://github.com/grafana/metrictank) 做贡献。最近我在集中研究如何在多个 Metrictank 集群之间搬运数据。

**你的 GitHub 和 Twitter 账号是？**

GitHub 上是 [fkaleo](https://github.com/fkaleo)，Twitter 上是 [@FlorianKaleo](https://twitter.com/floriankaleo)。

**空闲时间你喜欢做什么？**

我喜欢陪女儿 Alice，她精力充沛又充满好奇心。只要有可能，我也会为保护地球和气候做点事情。

**你喜欢在安静中写代码、听音乐、用白噪音，还是旁边有人说话？**

永远听音乐，不要有外界打扰或噪音。

**你最近一次刷完的剧是什么？**

[Borgen](https://en.wikipedia.org/wiki/Borgen_(TV_series))，或者说，丹麦政治放在别的国家面前还算温和。

**你有什么隐藏技能吗？**

我会开锁。别告诉别人。;)

---

## 总结

- **这是一篇人物介绍，不是技术文**：信息量集中在角色定位——同时承担 SRE、内部工具和存储引擎上游开发。
- **Metrictank 是当时 Grafana Labs 托管时序服务的底座**：它提供 Graphite 兼容的接口，让既有用户零改造接入。
- **「Graphite 兼容」意味着迁移成本为零**：老用户的查询语句和采集链路不用改，这也是托管服务能卖出去的前提。
- **优化目标被明确成两条**：延迟和内存，而不是功能数量——这是托管多租户时序库的典型取向。
- 一句话：这篇短文更像是 Metrictank 项目当年的一份人事注脚，而不是产品说明。
