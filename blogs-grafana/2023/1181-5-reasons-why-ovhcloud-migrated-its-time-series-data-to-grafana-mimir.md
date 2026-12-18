# OVHcloud 将时序数据迁移到 Grafana Mimir 的 5 个理由

> 原文标题：5 reasons why OVHcloud migrated its time series data to Grafana Mimir
> 原文链接：https://grafana.com/blog/5-reasons-why-ovhcloud-migrated-its-time-series-data-to-grafana-mimir/
> 发布日期：2023-05-06

---


## 核心要点

- 虽然许多远程存储方案都 100% 兼容 Prometheus，但这个世界是靠采用与活跃开发而成长的
- 为服务全球 140 万客户，我们需要一个可靠、可扩展的可观测性平台
- 近二十年来，OVHcloud 一直是云托管领域的领导者，自 2011 年起就是欧洲最大的供应商
- 由于 Grafana k6 灵活且可配置，我们的结果可以复现，整体基准测试基础设施也简化了
- 用 k6，我们可以高效评估所有远程存储方案

## 导读

*Wilfried Roset 自 2008 年起就是高性能计算领域的系统管理员，目前在 OVHcloud 负责开源数据库与可观测性环境。他带领一个专注于构建工业化、高韧性、高效解决方案的团队。*（全文分 5 个小节展开。）

---

近二十年来，[OVHcloud](https://www.ovhcloud.com/en/) 一直是云托管领域的领导者，自 2011 年起就是欧洲最大的供应商。为服务全球 140 万客户，我们需要一个可靠、可扩展的可观测性平台。

在寻找高韧性基础设施方案的过程中，我们的一个重点目标是找到能为运维与业务关键指标提供远程存储的选项。很快我们就认识到，评估技术选型并判断适合业务的后端变更，是一个极其耗时的过程。但最终，我们在所有工具中选择了 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)。

我在 [OVHcloud 博客](https://blog.ovhcloud.com/picking-our-prometheus-remote-storage/)上写了整个迁移到 Mimir 的过程——从概念验证到落地执行。但在这篇文章里，我想分享我们选择 Grafana Mimir 的方法论与思路，以便其他人能从我们在指标迁移过程中的经验中获益。

> ## 什么是远程存储，为什么重要？
>
> 像 Prometheus 这样的监控告警系统自带本地存储，可配置保留数小时到通常默认约 15 天的数据。而远程存储则支持长期数据保留。保留期越长，磁盘上的数据越多。对需要长期保存数据的公司来说，一个高性价比的方案是使用远程存储提供方，例如 Grafana Mimir。Prometheus 可以配置为在本地存储之外读写远程存储，从而支持用户数据的长期保存。想进一步了解 Prometheus 与远程存储，请参阅 [OVHcloud 的深入解析文章](https://blog.ovhcloud.com/welcome-to-prometheus-world-of-remote-storage/)。

## 1. 明确你的目标

要更好地应对你独特的技术挑战，必须选择具备必要特性的方案。以下是我们考量过、你也可能需要关注的一批特性：

- 多租户
- 限流
- 去重
- 删除
- 降采样（downsampling）

对我所在的团队（核心可观测性团队）来说，主要使命是提供高韧性的可观测性基础设施。依赖我们的团队很多，每个团队都有自己的特点，因此多租户对我们来说是必备能力。我们用多租户（以及限流）来避免「吵闹邻居」的副作用。Grafana Mimir 在集群与租户两个层面都提供了大量设置，确保一个租户不会影响其他租户或服务质量。

合规也是一个核心问题。由于 PromQL 是查询 Prometheus 的语言，检查 PromQL 合规性是选择存储方案的关键环节，因为它会影响结果准确性。所幸 Prometheus 社区已经解决了这个问题。（你可以在[这里找到合规性测试结果](https://promlabs.com/promql-compliance-tests/)。）

易用性也是我们考虑的因素；在运维层面，Grafana Mimir 的默认设置已达到生产可用状态。

## 2. 优先选择强大的社区

虽然许多远程存储方案都 100% 兼容 Prometheus，但这个世界是靠采用与活跃开发而成长的。今天兼容的方案，明天未必适合我们的需求。在 OVHcloud，开源从第一天起就刻在我们的基因里。开源不只是一种理念，更是我们构建[公有云](https://www.ovhcloud.com/en/public-cloud/)乃至整个公司的方式。我们不希望把客户锁定在我们的云里，我们提供透明且可逆的方案。把这一思路应用到内部决策与基础设施的核心，是再自然不过的事。

这就引出了第二点：社区。软件背后的社区有多健康、多庞大、多活跃？与他们联系、讨论问题是否容易？你能提出特性建议与 pull request（PR）吗？我们往往把「PR 会被 review、能找人帮忙排查 bug」当成理所当然，但事实未必如此。

Grafana Labs 有一个充满活力的[开源社区](https://community.grafana.com/?pg=5-reasons-why-ovhcloud-migrated-its-time-series-data-to-grafana-mimir&plcmt=in-text)可供使用。[Grafana Mimir 文档](https://grafana.com/docs/mimir/latest/?pg=5-reasons-why-ovhcloud-migrated-its-time-series-data-to-grafana-mimir&plcmt=in-text)是日常运维 Mimir 所必需的，写得很清晰，知识库也随时可用。你同样有机会回馈社区。我们选择 Grafana Mimir 的一个决定性理由，是 Grafana Labs 的核心价值观——他们对开源的认真程度与我们在 OVHcloud 一样。他们的团队热情、随和，在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=5-reasons-why-ovhcloud-migrated-its-time-series-data-to-grafana-mimir&plcmt=in-text) 中响应迅速。

## 3. 动手测试

如果你需要多租户，就去验证它。如果你需要降采样，也把它加进检查清单。深入一层、测试某项特性的极限很重要。测试是做出明智决策的唯一途径。

选定远程存储提供方之后，在上生产前进行基准性能测试很重要。Prometheus 既可以配置为从数据中读取查询（[remote_read](https://prometheus.io/docs/operating/configuration/#remote_read)），也可以把样本发送到远程存储（[remote_write](https://prometheus.io/docs/operating/configuration/#remote_write)），所以两种场景你都要测试。下面概述我们的方法论；如果你想要更多细节，我们在这篇文章中介绍了最初的做法：[如何对 remote write 存储做基准测试](https://blog.ovhcloud.com/prometheus-remote-storage-playground/)，并在另一篇文章中详述了最初的尝试：[如何对 remote read 存储做基准测试](https://blog.ovhcloud.com/benchmarking-prometheus-promql-performance/)。

我们从最初的尝试中学到很多——那些尝试昂贵、难以复现，而且主要聚焦写路径、缺少读路径的压力，这并不现实。好的基准测试必须准确且可复现，而我们最初的尝试过于复杂，无法做到这一点。

我们决定使用 [Grafana k6](https://k6.io/) 这个开源负载测试方案，把注意力集中在远程存储本身。由于 Grafana k6 灵活且可配置，我们的结果可以复现，整体基准测试基础设施也简化了。

> 💡 **译注**：remote_write 是 Prometheus 把采集到的样本「推」到远端长期存储的路径；remote_read 是 Prometheus 在本地数据不足时「拉」远端历史数据参与查询的路径。两者负载特征完全不同：写路径考验摄入吞吐与压缩，读路径考验查询并发与索引效率，因此需要分别压测。

省了多少时间啊！用 k6，我们可以高效评估所有远程存储方案。与之前的基准测试计划相比，这是显著的改进。我们在这篇文章中做了更详细的说明：[如何像专家一样对 Prometheus 做基准测试](https://blog.ovhcloud.com/benchmarking-prometheus-like-a-pro-with-k6/)。

下图示意读写两条路径的压测视角：

```
                    Prometheus                    远程存储（候选方案）
  ┌───────────┐    remote_write（写路径）    ┌────────────────────┐
  │ 抓取目标  │────────────────────────────▶│ 摄入 → 压缩 → 落盘 │
  │ /metrics  │  样本吞吐 / 延迟 / 内存      │  (对象存储)        │
  └───────────┘                              └────────────────────┘
  ┌───────────┐    remote_read（读路径）     ┌────────────────────┐
  │ PromQL    │◀────────────────────────────│ 索引 + 数据块读取  │
  │ 查询      │  查询并发 / P99 延迟         │                    │
  └───────────┘                              └────────────────────┘
```

k6 用脚本同时驱动两条路径，把「只压写不压读」这种不真实的测试方式纠正过来。

## 4. 权衡成本

任何方案决策中的一大因素都是总体拥有成本（TCO）。对远程存储来说，你既要考虑基础设施，也要考虑运维这些基础设施的团队。所有技术方案都依赖四类投入：

- 训练有素的工程师
- 计算资源
- 网络
- 存储

与许多云原生技术一样，Grafana Mimir 依赖时序数据的存放位置。这样做可以把存储与对象存储解耦，避免为了延长保留期而增加算力或更大磁盘。Grafana Mimir 中的数据还会被[压缩合并（compaction）](https://grafana.com/blog/2022/04/19/how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series/?pg=5-reasons-why-ovhcloud-migrated-its-time-series-data-to-grafana-mimir&plcmt=in-text)，以尽可能减小存储占用，从而带来成本效益的提升。

## 5. 为增长做准备

可扩展性是任何基础设施方案的必备要素。每种远程存储的扩展能力如何？你能每秒写入 2M 样本吗？能每秒回答 1M 次查询吗？能有总计 200M 活动序列吗？[能有 1B 活动序列吗](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=5-reasons-why-ovhcloud-migrated-its-time-series-data-to-grafana-mimir&plcmt=in-text)？做一个概念验证，就能为你提供清晰答案——这些问题是公司增长中必须考量的，而 Grafana Mimir 具备随 OVHcloud 一起扩展的灵活性。

我们迫不及待想看到用户用 Mimir 做出的一切美好事物，也很兴奋能回馈这个项目、帮助 Mimir 茁壮成长。

我想感谢与我一同经历这段旅程的团队：谢谢 Arnaud Sinays、Julien Girard、Nicolas Dupeux。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 虽然许多远程存储方案都 100% 兼容 Prometheus，但这个世界是靠采用与活跃开发而成长的
- 为服务全球 140 万客户，我们需要一个可靠、可扩展的可观测性平台
- 近二十年来，OVHcloud 一直是云托管领域的领导者，自 2011 年起就是欧洲最大的供应商

**行文脉络**

- 1. 明确你的目标
- 2. 优先选择强大的社区
- 3. 动手测试
- 4. 权衡成本
- 5. 为增长做准备

*（本段由正文结构与核心要点自动整理。）*
