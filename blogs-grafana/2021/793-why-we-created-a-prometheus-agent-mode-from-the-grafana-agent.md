# 我们为什么从 Grafana Agent 中做出一个 Prometheus Agent 模式

> 原文标题：Why we created a Prometheus Agent mode from the Grafana Agent
> 原文链接：https://grafana.com/blog/why-we-created-a-prometheus-agent-mode-from-the-grafana-agent/
> 发布日期：2021-11-17

---

## 核心要点

- 2021-10-29，Grafana Agent 的「无 TSDB」代码被合入 Prometheus 主干（PR #8785），并将随 Prometheus v2.32 发布，成为官方 Agent mode。
- Agent 模式的本质是砍掉 TSDB 依赖：保留全部抓取与 `remote_write` 代码，换来更低的内存与本地存储开销，代价是失去查询、recording rules 和告警。
- 从 2020-03-18 发布 Grafana Agent 到代码上游化，共走了约 19 个版本、20 个月；贡献的契机是「概念已被验证」。
- 作者用「异步协作」（asynchronous collaboration）描述 Grafana Agent 与 OpenTelemetry Collector 并存的关系：两条路线并行试错，比一开始就统一更容易收敛到成熟方案。
- 后续动作是把代码推广给 Thanos Ruler 等下游项目，并反向让 Grafana Agent 改用上游 Prometheus Agent 代码，最终只剩一份代码库。

## 导读

这篇文章回答一个很具体的问题：既然 Grafana Agent 已经是一个能用的「Prometheus 子集」，为什么还要花力气把它的代码搬进 Prometheus 官方仓库？答案是概念验证已经完成、而 Agent 的指标代码本来就完全依赖 Prometheus 代码，上游化能消除重复实现并解锁 agent 专属特性。文章顺带给出了一条从 2020 到 2021 的时间线，以及作者对「两个相似方案为什么可以并存」的方法论解释。读完你能理解 Agent 模式与你熟悉的全功能 Prometheus 在能力边界上的确切差异。

---

2021-10-29，对 Prometheus Agent 的初步支持被[合入](https://github.com/prometheus/prometheus/pull/8785)，并计划进入 [Prometheus](https://prometheus.io/) v2.32。

这个特性的历史有点长：

- 2020-03-18，我们[发布](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/?pg=why-we-created-a-prometheus-agent-mode-from-the-grafana-agent&plcmt=in-text)了 Grafana Agent——一个不需要 TSDB、仅靠 [remote write](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#remote_write) 发送指标的 Prometheus 子集。
- 2020-12-17，Prometheus 团队召开开发者峰会，[同意](https://docs.google.com/document/d/1iO1QHRyABaIpc6xXB1oqu91jYL1QQibEpvQqXfQF-WA/edit)在官方 Prometheus 项目中覆盖类似 Grafana Agent 的功能。
- 2021-01-27，我发布了一份[提案](https://docs.google.com/document/d/1cCcoFgjDFwU2n823tKuMvrIhzHty4UDyn0IcfUHiyyI/edit#)，说明可以如何通过把 Grafana Agent 代码上移来实现这件事。
- 2021-05-05，把 Grafana Agent 代码上移的初始 [PR](https://github.com/prometheus/prometheus/pull/8785) 被打开。
- 2021-10-29，该 PR 被合入 Prometheus 主分支。

走到今天花了不少时间，但我很高兴我们能用 [Grafana Agent 的代码](https://github.com/grafana/agent)为 prometheus/prometheus 仓库带来 agent 式的功能。在[发布博文](https://prometheus.io/blog/2021/11/16/agent/)中，Prometheus 维护者 Bartłomiej Płotka 写道：Agent 模式让指标的摄入更容易横向扩展，是「对 CNCF 生态中某些部署方式的游戏规则改变者」。

## Grafana Agent

2020 年我们首次发布 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=in-text) 时只有一个目标：成为 Prometheus 面向云优化的子集，并且复用同一套久经考验的 Prometheus 代码。做法是把 Prometheus 裁剪成「agent 模式」——除依赖 TSDB 的部分之外，复用全部 Prometheus 代码。

这带来几个独特的取舍。当目标是一个兼容 Prometheus 的 remote write 端点时，你用的内存和存储更少，但本地会失去依赖 TSDB 的功能，比如查询、recording rules 和告警。

下图对比两种形态的能力边界：

![全功能 Prometheus 抓取后写入本地 TSDB 再提供查询与告警；Agent 模式复用同一套抓取与 remote_write 代码，但省掉 TSDB，因此本地无查询、无 recording rules、无告警。](/images/posts/grafana/793-why-we-created-a-prometheus-agent-mode-from-the-grafana-agent/01-agent-vs-prometheus.svg)

十九个版本之后，变化很大。我们陆续加了内置 Prometheus exporter 的支持（称为[集成](https://grafana.com/docs/agent/latest/configuration/integrations/?pg=blog&plcmt=in-text)）、面向把 Grafana Agent 当作服务托管的运维方的[可扩展模式](https://grafana.com/docs/agent/latest/scraping-service/?pg=blog&plcmt=in-text)、对 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 兼容日志的支持，最后还有面向 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 的 OTLP 链路支持。

今天我会说，Grafana Agent 作为一个项目有三个主要目标：

1. 成为一套有主见的开源遥测栈的最佳搭档：指标用 Prometheus、日志用 Grafana Loki、链路用 Grafana Tempo。这三个项目有大量共同点，彼此配合得很好。
2. 支撑新的用例（即人们会怎么用 Grafana Agent 转发遥测数据），而这些用例又反过来服务第一个目标。[host filtering 模式](https://grafana.com/docs/agent/latest/operation-guide/?pg=why-we-created-a-prometheus-agent-mode-from-the-grafana-agent&plcmt=in-text#host-filtering/?pg=blog)和「一个没有存储的 Prometheus」这个概念都是例子。
3. 把验证过的用例分享给更大的生态，从而整体强化开源可观测性。我们把 [SigV4 支持](https://github.com/prometheus/prometheus/pull/8509)共享给 Prometheus 就是这么做的一次，Prometheus Agent 则是又一个例子。

我不会假装第一个目标不模糊。「最佳」是主观的，不过我倾向于用性能、兼容性和可用用例三者的组合来衡量它。可用用例会延续到第二个目标，而我认为这也正是这个项目对用户、维护者和贡献者最令人兴奋的地方。

### 异步协作

当然，我们并不声称自己是创新的主谋，勇敢地去啃别人都不支持的用例。像 [OpenTelemetry Collector](https://github.com/open-telemetry/opentelemetry-collector) 这样的项目同时在支持类似的 Prometheus Agent 用例。基于这一点，你可能会想：两个相似的方案并行存在是否合理？

我认为开源带来了一种我想称为「异步协作」（asynchronous collaboration）的东西。意思是多个项目可以通过并行探索多种方案来共同推进。这种并行最终会带来更强的方案，让所有人受益。异步协作更常见的叫法是「竞争」，但我在这里想给它一个专门的词，以展示它对可观测性生态的好处。

异步协作让各项目从多个视角收敛到同一个问题的解法上，从而更快迭代出更成熟的方案。目前 Grafana Agent 和 OpenTelemetry Collector 做了不同的取舍，现在判断它们未来是否会汇合还太早。只要它们并行存在，两个方案就能并行迭代，并从对方身上学到东西。

这类协作只有在开源和开放标准下才可能发生，我坚信它比今天一开始就选定单一方案更能带来好的未来。

### 什么时候该贡献？

当然，异步协作只有在存在某种终局意图时才有价值——不管是捐赠代码，还是把两个不同想法合并成一个新的。一旦这个周期结束，两个项目都会因为服务更广的社区、支持更多用例而变得更强。

我认为 Prometheus Agent 是近期「捐赠代码」这条路线上最大的例子。在过去的 20 个月里，我们为 Prometheus 验证了 agent 概念（也就是 Grafana Agent 那个没有 TSDB 的内核）。概念验证完成后，正是结束这个周期、把它上移的完美时机。考虑到 Grafana Agent 的指标代码完全依赖其它 Prometheus 代码，把代码专门搬到 Prometheus 项目里是合理的。

Prometheus 官方支持 agent 用例，为一些以前可能说不通的 agent 专属特性打开了门。这些特性最终也可能进入 Grafana Agent，让两个项目同时变强。

你还可以想象，结束一个异步协作周期会带来更多周期：现在 Prometheus 和 Grafana Agent 都有机会并行去探索新的用例。

> 💡 **译注**：这段是全文最容易误读的地方。作者说「两个方案并行是好事」，但紧接着就给并行设了前提——必须有人打算在某个时点收敛（捐代码、合并想法）。因为 Grafana Agent 的指标代码本来就是从 Prometheus 复制来的，两边一旦分叉，每修一个 bug 都要修两次，并行的成本会迅速超过收益。所以「概念验证完成」就是收敛信号：先把上游没做过的事在旁支做出来，再一次性还回去。

## 下一步

Prometheus Agent 已经合入，第一步是把时间投入到帮它变得像 Grafana Agent 一样稳定。

接下来，我们想帮助把代码分享给能从中受益的项目。比如 [Thanos](https://thanos.io/)（用于 Thanos Ruler）目前用的是一份 Grafana Agent 指标代码的拷贝，现在可以改成使用官方上游方案了。

当然，我们也会更新 Grafana Agent 去使用 Prometheus Agent 的代码，这样只保留一份代码库。

最后，我们会围绕已识别的其它 agent 专属用例[开始讨论](https://github.com/prometheus/prometheus/issues/9637)，看哪些可以共享给 Prometheus Agent。

## 参与进来！

鉴于 Grafana Agent 的范围定义得很紧，我一直喜欢把它看成「孕育新用例、终有一天惠及更广受众」的理想之地。

我很欢迎任何人来贡献想法和用例，帮这个生态尽可能多地启动异步协作周期。如果你想参与，可以把想法作为 issue 提到 [Grafana Agent 仓库](https://github.com/grafana/agent)，到我们 [Slack](https://slack.grafana.com/?pg=why-we-created-a-prometheus-agent-mode-from-the-grafana-agent&plcmt=in-text) 的公开 #agent 频道找我们聊，或者参加每月的[社区会议](https://docs.google.com/document/d/1TqaZD1JPfNadZ4V81OCBPCG_TksDYGlNlGdMnTWUSpo)。

当然，Prometheus 自己的开发者社区在这里值得特别致意。如果你有兴趣为 Prometheus Agent 贡献想法、issue 或代码，请访问他们的[仓库](https://github.com/prometheus/prometheus)。同样，如果你想支持 OpenTelemetry 的 agent 用例，他们的仓库里有一份[贡献指南](https://github.com/open-telemetry/opentelemetry-collector/blob/main/CONTRIBUTING.md)帮你起步。

---

## 总结

- **Agent 模式的取舍是「换掉本地能力，换到规模与成本」**：省掉 TSDB 意味着内存与本地磁盘开销下降，但也意味着这台 agent 上不再有查询、recording rules 和告警——需要这些就得另配 Prometheus 或后端。
- **上游化不等于功能分叉**：Prometheus Agent 的代码来自 Grafana Agent，合入后两者的计划是让 Grafana Agent 反过来改用上游代码，收敛成单一代码库；这也是判断这次贡献是否成功的关键指标。
- **横向扩展主要发生在摄入侧**：Bartłomiej Płotka 强调的价值是 ingestion 更容易水平扩展，而不是查询侧——查询仍然落在接收 remote write 的后端上。
- **「异步协作」的适用边界要看清**：它成立于「多条路线终会收敛」的前提下，如果两条路线长期不收敛，重复维护成本会变成负担。
- 想跟进 agent 专属特性的讨论，入口是 prometheus/prometheus 的 issue #9637 与 Grafana Agent 仓库。
