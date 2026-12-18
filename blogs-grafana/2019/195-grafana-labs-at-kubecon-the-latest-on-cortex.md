# Grafana Labs 在 KubeCon：Cortex 最新进展

> 原文标题：Grafana Labs at KubeCon: The Latest on Cortex
> 原文链接：https://grafana.com/blog/grafana-labs-at-kubecon-the-latest-on-cortex/
> 发布日期：2019-05-22

---

## 核心要点

- Grafana Labs 用 Cortex 支撑 Grafana Cloud 里的 Hosted Prometheus 已超过一年，评价是「极其稳定，而且最近变得非常快」。
- 查询侧已能把最重负载压到平均约 40ms、P99 低于 400ms，部分查询比优化前快 100 倍。
- 支持一对（或多台）高可用 Prometheus 同时写入，摄入时去重，整条管道不再依赖单点 Prometheus。
- 引入了单进程/单二进制的「易用版 Cortex」，同一份代码在生产上仍可拆成微服务部署。
- 过去一年补齐了 HA Ruler：recording rules 可水平扩展，预聚合更多数据、让查询更快。
- 路线图：近期切第一个正式发布版本，之后按月发版并附 changelog；1.0 之前要做 WAL，1.0 之后要用 Prometheus TSDB blocks 让运行成本降一个数量级。

## 导读

这篇是 2019 年 KubeCon EU 期间 Grafana Labs 对 Cortex 的一次整体交底：Cortex 是什么、过去一年改了哪些东西、接下来要往哪走。它回答的核心问题是——当你有多个集群、多套 Prometheus 时，指标该怎么汇到一起并长期留存。结论是走「水平扩展 + 多租户 + 对象存储」的集中式集群，同时用单二进制形态降低起步门槛。读完你能看清当时 Cortex 的架构取舍、性能数字的量级，以及为什么「master 分支很稳」反而不该是长期运维方案。

---

Grafana Labs 已经用 [Cortex](https://github.com/cortexproject/cortex) 跑了一年多，为 [Grafana Cloud](https://grafana.com/cloud?pg=grafana-labs-at-kubecon-the-latest-on-cortex&plcmt=in-text) 里的 Hosted [Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-labs-at-kubecon-the-latest-on-cortex&plcmt=in-text) 提供支撑。我们非常满意：它一直极其稳定，而且最近变得快得惊人。下面说说 Cortex 是什么、过去一年我们对它做了什么、以及未来几个月打算做什么。

## Cortex 是什么？

Cortex 是一个与 Prometheus 兼容的时间序列数据库，它在若干 Prometheus 所做的取舍上走了不同的路。Cortex 是 [CNCF Sandbox](https://www.cncf.io/sandbox-projects/) 项目。

**全局聚合**

Cortex 是水平可扩展的，不受单机性能限制。它可以通过集群把多台机器的资源聚合起来，理论上可以无限扩展！Cortex 同时是高可用的，数据在多台机器间复制，因此能容忍机器故障且对用户无影响。

*（图：Cortex 水平可扩展）*

这两项特性让你可以运行一个中心化的 Cortex 集群，让多个 [Prometheus](https://www.youtube.com/watch?v=B_CDeYrqxjQ) 把数据发往这里。然后你就可以用一条查询在一处查所有数据，得到指标的全局聚合视图。

当你运行多个地理上分散的 Kubernetes 集群、每个集群都有自己的专属 Prometheus 服务器时，这特别有用。让它们都把指标发到你的 Cortex 集群，就可以在一个地方跑全局查询，聚合来自多个集群的数据。

下图示意多集群汇聚的形态：

![每个集群部署一对高可用 Prometheus，通过 remote_write 写入同一个 Cortex 集群；写入时去重，查询侧因此拿到跨集群的全局视图，而不是 N 份互相孤立的数据。](/images/posts/grafana/195-grafana-labs-at-kubecon-the-latest-on-cortex/01-flow.svg)

**容量规划与长期趋势**

Cortex 为 Prometheus 提供持久的长期存储；它把数据存到多种云存储服务里（Google Bigtable、GCS、AWS DynamoDB、S3、Cassandra 等）。Cortex 借助云存储为历史数据提供快速查询。

长期存储使容量规划和长期趋势分析成为可能。你可以回到一年前看当时用了多少 CPU，从而规划下一年的增长。你也可以观察长期性能趋势之类的东西，比如帮助定位是哪个版本让延迟变差了。

**一个集群，多个团队**

Cortex 支持原生多租户；单个 Cortex 集群内可以有多个互相隔离的实例。

*（图：Cortex 多租户）*

多租户让许多团队能安全地共享同一个 Cortex 集群，各自拥有隔离、独立的 Prometheus「实例」——不必承担运维多套独立集群的开销。简单说，认知负担更小。

## Cortex 过去一年的进展

收购 Kausal 之后，Grafana Labs 在过去一年里对 Cortex 项目投入很大。以下是我们推动的一些变化：

**「易用版 Cortex」：** 我们构建了单进程/单二进制的单体 Cortex 架构，让上手和试水更容易。同一个二进制在生产上也可以用于一组拆分开的微服务。这项工作深受 [Loki 里类似做法的成功](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/?pg=grafana-labs-at-kubecon-the-latest-on-cortex&plcmt=in-text)启发。

![同一份代码的两种运行形态：单二进制把全部组件塞进一个进程，适合起步；生产环境再按 distributor / ingester / querier 拆开、各自横向扩展。](/images/posts/grafana/195-grafana-labs-at-kubecon-the-latest-on-cortex/02-compare.svg)

**查询性能：** 过去一年我们为 Cortex 构建了并行化、带缓存的查询引擎，并优化了 Cortex 的索引与查询处理。部分查询快了 100 倍。在生产集群里最重的负载上，我们现在能做到平均查询延迟约 40ms、P99 低于 400ms。

**HA Ruler：** 现在你可以水平扩展 recording rules，预聚合多得多的数据，从而让查询更快。

**从高可用 Prometheus 对摄入数据：** Cortex 一直是高可用的，但它的数据来源一直是单一事实源——每个集群只有一个 Prometheus 节点。现在我们支持高可用的 Prometheus 对（或更多），让整条管道具备高冗余与复制能力。数据在摄入时去重。

*（图：Cortex 可无限扩展）*

## Cortex 的下一步

Cortex 天生是有状态应用，这让持续部署之类的做法变得有挑战。在 Grafana Labs，我们一直保持每周发一次版，通常在每周一：把最新的 master 部署到开发与预发环境，跑上几天，抓 bug，然后推进到生产。

Cortex 的 master 分支已经相当稳定，其他运行 Cortex 的人也在部署 master。我们也很重视向后兼容，新特性默认关闭、放在 feature flag 后面。但这也意味着，除非运维者密切跟踪变更，否则就会错过改进。虽然目前还没有人提出顾虑，但我们不认为这是长久的可行方案。

我们即将切出 Cortex 的第一个正式发布版本，并计划每月切一个新版本、附上详细 changelog，让社区能跟上进展、知道如何升级到最新最好的版本。

Grafana Labs 自己仍会跑 master，以确保我们的用户拿到 Cortex 最好的部分。我们也会确保 master 对那些想部署前沿代码的人依然非常稳定。

我们做完了吗？还没有。通往 1.0 的路上还包括：加入 WAL（write-ahead log，预写日志）以提升持久性，以及废弃旧的 flag 与索引 schema 版本。而 1.0 之后的目标包括使用 Prometheus TSDB blocks，让 Cortex 的运行成本降低一个数量级。

> 💡 **译注**：这里「master 很稳所以大家都跑 master」为什么不可持续，值得展开一句。滚动部署一个**有状态**的时序数据库，最难的不是启动新版本，而是「回滚」：数据已经被新版本按新格式写过，旧版本未必读得回来。于是 upgrade 与 downgrade 都变成一次数据迁移，运维者必须先知道 master 里改了什么才能判断风险——而 master 没有 changelog，只有 commit。按月发版 + 详细 changelog 的真正价值不是「有个版本号」，而是把「我能不能安全升级」这个问题变成可查的契约。也正因如此，新特性一律放在默认关闭的 feature flag 后面：开关的目的不只是稳妥，而是让「同一份发布版」能同时服务保守与激进两类用户。

**想了解更多？加入 GitHub 上的 [Cortex 项目](https://github.com/cortexproject/cortex)。**

## 总结

- Cortex 相对 Prometheus 的核心差异是「单机 → 集群」：水平扩展、跨机器复制、原生多租户，从而支持跨集群的全局聚合查询。
- 长期数据落在云对象存储/宽表（Bigtable、DynamoDB、S3、GCS、Cassandra），本地磁盘只承担近期数据，这是它能长期留存又保持查询速度的前提。
- 过去一年的三个重点：查询引擎并行化与缓存（最重负载 ~40ms 平均、<400ms P99）、HA Ruler、以及从 Prometheus 高可用对摄入并在写入时去重。
- 单二进制与微服务拆分布局共用同一份代码，起步成本与生产可扩展性不必二选一。
- 边界：Cortex 是有状态服务，滚动升级与回滚都要考虑数据格式兼容；只靠「master 很稳」当发布策略，会让运维者错过改进也承担隐性风险。
- 1.0 前的关键补强是 WAL（提升持久性）与清理旧 flag/schema；1.0 后的成本优化方向是采用 Prometheus TSDB blocks。
