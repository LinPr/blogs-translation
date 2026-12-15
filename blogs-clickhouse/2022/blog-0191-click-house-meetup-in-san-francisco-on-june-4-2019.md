# ClickHouse 旧金山 meetup：2019 年 6 月 4 日

> 原文标题：ClickHouse Meetup in San Francisco on June 4, 2019
> 原文链接：https://clickhouse.com/blog/click-house-meetup-in-san-francisco-on-june-4-2019
> 发布日期：2022-07-12
> 原文作者：ClickHouse Editor

---

## 核心要点

- 第 23 次 ClickHouse meetup 于 2019 年 6 月 4 日在 CloudFlare 旧金山办公室举办，由 Altinity 联合组织，到场约 35 人。
- 到场者多为旧金山与湾区有实战经验的 ClickHouse 用户，因此议程以经验交流为主而非入门科普。
- 四段议程依次是：Altinity CEO Robert Hodges 的开场、Segment.com 的 Alan Braithwaite 的闪电演讲、Alexander Zaitsev 讲 Kubernetes operator、Alexey Milovidov 讲新特性与路线图。
- Kubernetes 那场反响最好——即便对数据库这类有状态负载，Kubernetes 在当时也已经非常流行。
- 幻灯片在 GitHub 上公开：[clickhouse-presentations 的 meetup23 目录](https://github.com/clickhouse/clickhouse-presentations/tree/master/meetup23)。

## 导读

这条通告记录的是第 23 次 ClickHouse meetup：湾区的老用户聚在 CloudFlare 办公室，聊的是各自怎么用。规模不大，只有 35 人左右，但议题密度很高——从 Segment 的实际使用经验，到 Kubernetes 上的 ClickHouse operator，再到官方的新特性路线图。读完你能知道当时湾区用户在关心什么，以及为什么 Kubernetes 那场讨论最热烈。原文只有两段，本文按此如实翻译，未补写原文不存在的演讲细节。

---

第 23 次 ClickHouse meetup 在旧金山 CloudFlare 办公室举办，由 Altinity 联合组织。到场约 35 人，其中大多数是来自旧金山与湾区、经验丰富的 ClickHouse 用户。活动以 Altinity CEO Robert Hodges 的介绍开场，随后是来自 Segment.com 的 Alan Braithwaite 的闪电演讲，讲他们使用 ClickHouse 的经验。接下来 Alexander Zaitsev 关于 Kubernetes 版 ClickHouse operator 的演讲获得了听众的极大关注——因为 Kubernetes 实际上即便对数据库而言也非常流行。最后是 ClickHouse 开发者 Alexey Milovidov 的演讲，介绍新特性与即将推出的特性，并给出路线图。会上还就几个最受关注特性的实现细节与设计进行了讨论。我们很高兴能在 meetup 上与 ClickHouse 的贡献者们见面。本次活动的幻灯片[已在 GitHub 上提供](https://github.com/clickhouse/clickhouse-presentations/tree/master/meetup23)。

我们看到旧金山与湾区对 ClickHouse 活动的需求持续增长，因此已经着手规划下一场活动。

> 💡 **译注**：为什么 2019 年「Kubernetes 上的 ClickHouse」会是最热的一场？因为那年有两种力量撞在一起：一是 Kubernetes 已经从无状态服务扩展到有状态负载（StatefulSet、PVC、本地盘调度都成熟了），二是 ClickHouse 的集群拓扑本身很别扭——它没有中心化的元数据服务之外的编排逻辑，分片与副本靠配置文件和 ZooKeeper 描述，扩缩容要手工搬数据。Altinity 的 operator 想解决的正是「把这份人工编排写进 CRD」。真正的答案要到后来 ClickHouse 自己推出 ClickHouse Keeper（替代 ZooKeeper）和 ClickHouse Cloud 才算给出，但在 2019 年，operator 是社区唯一现实的选择。

---

## 总结

- 这是第 23 次 ClickHouse meetup，2019 年 6 月 4 日在 CloudFlare 旧金山办公室，由 Altinity 联合组织，到场约 35 人。
- 参会者以湾区有实战经验的用户为主，所以议程偏经验交流：Segment.com 的实际使用、Kubernetes operator、官方新特性与路线图。
- 最受关注的是 Kubernetes 集成的演讲，反映出当时社区对「在有状态集群上跑 ClickHouse」的强烈需求。
- 幻灯片入口是 GitHub 上的 `clickhouse-presentations` 仓库 `meetup23` 目录。
- 原文明确表示湾区需求在增长，下一场已在筹备中。页头发布日期 2022-07-12 是归档时间戳，真实活动时间是 2019 年 6 月 4 日。
