# 为什么 Grafana Labs 提供的是最好的云端 Prometheus

> 原文标题：Why Grafana Labs delivers the best Prometheus in the Cloud
> 原文链接：https://grafana.com/blog/why-grafana-labs-delivers-the-best-prometheus-in-the-cloud/
> 发布日期：2020-12-19

---

## 核心要点

- AWS 在 2020-12-15 的 re:Invent 主题演讲中发布了托管 Prometheus 服务，底层用的是 CNCF 的 Cortex 项目。
- Grafana Labs 应 AWS 之邀为 Cortex 补了三项能力：shuffle sharding（租户隔离与扩展性）、新的 Query Scheduler（提升 Query Frontend 扩展性）、容忍整个可用区故障。
- Grafana Cloud 与 AWS 托管版的差异被归纳为三类：在 Cortex 之上加的功能、更简单更省钱的计费、以及对 Prometheus/Cortex 的维护者话语权。
- 计费只按写入量算，官方称同等负载下可比 AWS 便宜 5 倍以上，且保留期更长（13 个月）。
- Grafana Labs 雇用了 8 位 Cortex 维护者中的 5 位、17 位 Prometheus 维护者中的 6 位。

## 导读

这篇是 Grafana Labs 对「AWS 也做托管 Prometheus 了，你为什么还要用 Grafana Cloud」的正面回答，作者是 Cortex 的共同创建者之一。结论不是「我们更好」这种空话，而是三层可验证的差异：Grafana Cloud 在开源 Cortex 之上叠了细粒度权限、集成向导、Loki/Tempo 联动与专属 Grafana 实例；计费只算写入量、保留 13 个月；以及最关键的一条——维护者席位决定了谁能影响这两个项目的走向。读完你能分清「托管 Prometheus 服务」这个品类里各家共享的底座（Cortex）与各自加的价值，也能理解作者为什么把 AWS 采用 Cortex 称作对项目的「信任票」而不是威胁。

---

过去几个月里，陆续有多家服务商推出了托管 Prometheus 服务。这印证了 Prometheus 项目的走红，以及它如何成为指标领域事实上的标准。

托管 Prometheus 版图里最新的公告来自 AWS。在 12 月 15 日的一场 re:Invent 主题演讲中，Amazon 发布了它的 AWS Managed Service for Prometheus。该服务基于 [CNCF 的 Cortex 项目](https://cortexmetrics.io/)构建——那是我和 Julius Volz 四年多前启动的开源、可水平扩展、兼容 Prometheus 的项目。我想借这个机会热烈欢迎他们加入 Prometheus-as-a-Service 俱乐部！我们认为 AWS 选择 Cortex 是个好决定，也把这看作对项目的巨大信任票。

Grafana Labs 代表 AWS 对开源 Cortex 项目做了一些改进，例如扩展它提供的可扩展性与隔离能力。作为与 AWS 合作的一部分，我们把 “shuffle sharding”（一种改善租户隔离与扩展性的方式）加进了 Cortex，构建了新的 Query Scheduler（用于提升 Query Frontend 组件的扩展性），并让 Cortex 能够容忍整个可用区（Availability Zone）故障。与 AWS 团队的紧密合作非常愉快。

我们深度投入于 Cortex 项目的成功，以及每一位采用它的用户。AWS 团队所做的扩展性测试、提出的意见与评审，对这批新特性的快速落地价值无可估量。

> 💡 **译注**：这三个改动分别解决 Cortex 在多租户大集群下的三个不同瓶颈，值得分清楚。shuffle sharding 解决的是「吵闹邻居」——它把每个租户的实例集合从「全体」缩小到「随机抽出的一个小子集」，于是故障和热点只影响少量租户，而不是所有人。Query Scheduler 解决的是查询放大——Query Frontend 把一个大查询拆成许多子查询后，如果直接并发打给 querier，慢租户会挤占全部并发；加一层调度器才能做队列、租户级限流与公平调度。AZ 容错则是把「单副本失效」提升到「整机房失效」级别，靠的是副本跨 AZ 放置与 quorum 读写，这也是托管服务敢承诺 SLA 的前提。

既然你从 AWS 就能拿到 Hosted Prometheus，那为什么还要用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=why-grafana-labs-delivers-the-best-prometheus-in-the-cloud&plcmt=in-text)？我们认为关键差异可以归为三类：

**Grafana Cloud 不只是 Cortex**：我们在开源 Cortex 项目之上加了许多功能，例如：

- 细粒度访问控制，让你能限制谁能访问哪些指标；
- 一套精心设计的 integrations 向导，把 Dashboard、Alert 与 Exporter 打包在一起，让监控目标系统变得快速而简单；
- 与同样受 Prometheus 启发的日志聚合方案 [Loki](https://grafana.com/oss/loki/?pg=why-grafana-labs-delivers-the-best-prometheus-in-the-cloud&plcmt=in-text) 以及追踪方案 [Tempo](https://grafana.com/oss/tempo/?pg=why-grafana-labs-delivers-the-best-prometheus-in-the-cloud&plcmt=in-text) 的深度集成；
- 一个专属的 Grafana 实例，自带原生集成的 Prometheus Alerts 与 Rules UI。

**Grafana Cloud 可以更简单、更具成本效益**：我们的定价结构只考虑写入量，在可比负载下成本可能比 AWS 低 5 倍以上。我们还提供更长的保留期（13 个月），并且借助 Grafana Agent，只有一样东西需要部署和管理——这简化了你的 Prometheus 之旅。我们刚刚公布了新的 Grafana Cloud 免费与付费方案，以适配各种使用场景——[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

**Grafana Labs 是 [Prometheus](https://grafana.com/oss/prometheus/?pg=why-grafana-labs-delivers-the-best-prometheus-in-the-cloud&plcmt=in-text) 与 [Cortex](https://grafana.com/oss/cortex/?pg=why-grafana-labs-delivers-the-best-prometheus-in-the-cloud&plcmt=in-text) 的专家**：Grafana Labs 的员工创建了 Cortex 项目，并推动它发展了四年多；8 位 Cortex 维护者中有 5 位是我们雇佣的，我们加起来有十多年运行 Cortex 的经验。我们还雇佣了 17 位 Prometheus 维护者中的 6 位，确保这两个项目保持紧密一致。我们帮助过许多组织采用 Prometheus，吸取过那些惨痛的教训，也看清了我们可以帮你避开的常见陷阱。

![两者的分层关系：AWS 托管服务与 Grafana Cloud 共享同一套开源底座（Prometheus + Cortex），差异集中在底座之上的企业功能、计费模型与运维界面。](/images/posts/grafana/563-why-grafana-labs-delivers-the-best-prometheus-in-the-cloud/01-stack-compare.svg)

近年涌现出大量提供托管 Prometheus 的公司，这只会让你更容易为可观测性栈挑选多样化的服务商组合，并避免相关性故障。我们很兴奋能进入 Cortex 与 Prometheus 项目的新阶段，也期待在未来多年里与 AWS 合作。

P.S. 想要扩展 Prometheus 的最佳方案，但用不了云？我们还提供 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=why-grafana-labs-delivers-the-best-prometheus-in-the-cloud&plcmt=in-text)，把 Grafana Cloud 的全部功能带到本地部署或自管理环境中。

---

## 总结

- **底座是共享的，差异在底座之上**：AWS 托管服务与 Grafana Cloud 都以 Cortex 为核心，真正拉开距离的是细粒度权限、集成向导、Loki/Tempo 联动与专属 Grafana 实例这些「上层能力」。
- **计费维度决定了成本结构**：只按写入量计费意味着查询量与序列基数不会直接放大账单，这也是「便宜 5 倍」这个说法成立的前提，比较时务必对齐写入量、保留期与查询负载。
- **维护者席位是长期变量**：8 位 Cortex 维护者中 5 位、17 位 Prometheus 维护者中 6 位在 Grafana Labs，这决定了谁能推动协议与实现的演进方向。
- **三个 Cortex 改进各有明确靶心**：shuffle sharding 治吵闹邻居，Query Scheduler 治查询放大与公平调度，AZ 容错治整机房级故障。
- **不喜欢被单一供应商绑定是合理策略**：作者自己也建议选择多样化服务商组合以避免相关性故障——这句话同样适用于评估 Grafana Cloud。
- 一句话：Cortex 让「托管 Prometheus」成为可复制的品类，而各家真正的产品差异在它上面的那一层。
