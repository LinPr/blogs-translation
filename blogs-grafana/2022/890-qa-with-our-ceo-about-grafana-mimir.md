# Grafana Mimir 问答：与 Grafana Labs CEO Raj Dutt 的对话

> 原文标题：Grafana Mimir Q&A with Grafana Labs CEO Raj Dutt
> 原文链接：https://grafana.com/blog/qa-with-our-ceo-about-grafana-mimir/
> 发布日期：2022-03-31

---

## 核心要点

- Mimir 是 Cortex 的分叉，起步版本号 2.0，把 Cortex 与原先只随商业产品发布的代码合到一起，以 AGPLv3 开源。
- 分片 compactor 支撑「无限基数」，已在生产环境验证超过 10 亿活跃 series；分片查询引擎负责高基数下的查询速度。
- 分叉的直接原因是许可：CNCF 项目必须保持 Apache 2.0，这一约束让 Grafana Labs 无法把改进回贡 Cortex，只能另起一个 AGPLv3 项目。
- Grafana Labs 不再安排员工在工作时间做 Cortex，但个人仍可自由贡献；截至发稿，Cortex 已有 3 位非 Grafana Labs 的维护者。
- 不锁定用户：100% 兼容 PromQL、100% 兼容 Prometheus remote write、沿用 Prometheus TSDB 的磁盘格式。
- Grafana Cloud Metrics 与 GEM 已基于 Mimir 运行数月，GEM 2.0 将与 Mimir 2.0 同版本发布。

## 导读

这是 Mimir 发布当天与 CEO Raj Dutt 的一问一答，问题来自 Grafana 内部员工。它比公告本身更直接地回答了那些不好答的问题：为什么非要分叉而不是继续贡献 Cortex？AGPLv3 会不会拖累采用？Cortex 项目以后怎么办？是否在针对超大规模云厂商？Raj 的回答把「开源治理」「许可证边界」「Prometheus 的上下游关系」这几件事串了起来，也是理解 Grafana Labs 后续几年开源策略的一手材料。

---

*当 Grafana Labs CEO 兼联合创始人 Raj Dutt 向团队宣布公司将推出 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 时，我们就知道，除了[公开发布公告](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=blog&plcmt=body-txt)，还应该配一篇问答。我们向 Grafanistas 收集了问题，Raj 在这里作答。*

## 什么是 Grafana Mimir？

Grafana Mimir 是我们面向指标的下一代开源可扩展时间序列数据库；它是 Cortex 与此前只随商业产品发布的代码的结合体。Mimir 托管在 <https://github.com/grafana/mimir>，采用 AGPLv3 许可。

借助 Mimir，我们扩展了 Cortex，用水平可扩展的「分片」compactor 架构来支持无限基数。这套架构已经[在生产环境经过测试和打磨](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=qa-with-our-ceo-about-grafana-mimir&plcmt=in-text)，可支撑超过 10 亿活跃 series。Mimir 还通过水平可扩展的分片查询引擎支持极速的高基数查询。我们提供了生产可用的 Grafana 仪表盘、告警规则和 playbook，让运维 Grafana Mimir 变得容易。还有用于「自助运维」的工具与自动化：TSDB 内省、bucket 分析、流量分析等等。而且 Mimir 比 Cortex 更易部署，文档也更好、更全。

Mimir 不只是最好的可扩展、兼容 Prometheus 的 TSDB；我们很快还会提供对 OpenTelemetry、Graphite、Influx 和 Datadog 兼容指标写入的原生支持。此外，我们借这次机会移除了大量遗留代码，例如基于 chunk 的存储引擎和基于 SQL 的配置存储。我们还大幅简化了配置，删掉不必要的选项，并把默认值更新为我们在生产环境中实际使用的值。

## 为什么现在做这个改变？

时机感觉对了。[Grafana Cloud Metrics](https://grafana.com/products/cloud/features/?pg=qa-with-our-ceo-about-grafana-mimir&plcmt=in-text#cloud-metrics) 和 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=qa-with-our-ceo-about-grafana-mimir&plcmt=in-text) 里有很多改进，我们想开源出来。同时，把这些特性以 Apache 2.0 许可发布，又不符合我们的策略。

要同时满足这两个约束，唯一的办法就是用 AGPLv3 许可这些代码。

## 那 Mimir 是 Cortex 的一个分叉吗？为什么不把这些特性直接加到 Cortex 里？

是的，Mimir 是 Cortex 的分叉。

在 Grafana Labs，我们坚信开源的力量，它写在我们的 DNA 里。我们也相信，只有背后有可持续的商业模式、能雇佣世界上最优秀的开发者来推动项目前进，才能做出最好的开源。这就是 Grafana Labs 的使命。

Cortex 是一个采用 Apache 2.0 许可的 CNCF 项目，绝大多数贡献来自 Grafanistas。使用 Cortex 的包括世界上一些最大的云厂商和 ISV，它们能以更低的成本提供 Cortex，因为它们对项目开发的投入并不对等。

这让我们走上了一条把许多对 Cortex 的改进保持闭源的路。与其让代码继续闭源，我们认为自己找到了一个既能让它开源、又能建立可持续商业的办法。我们觉得 AGPLv3 许可加 CLA 的组合可以实现这一点。

> 💡 **译注**：CLA（Contributor License Agreement，贡献者许可协议）是这里的第二个关键词。它要求贡献者把版权或授权授予项目方，项目方才能合法地做「双重许可」——同一份代码既以 AGPLv3 开源，又向不愿受 copyleft 约束的客户提供商业授权。没有 CLA，项目方无权更改自己项目的许可条款，所谓「开源 + 商业版」的双轨模式就无从谈起。这也是为什么 AGPLv3 项目往往同时要求签 CLA。

[所有 CNCF 项目都必须是 Apache 2.0 许可](https://github.com/cncf/foundation/blob/main/charter.md)。这一限制也让我们无法把改进回贡给 Cortex。

## 为什么叫 Grafana Mimir？Mimir 怎么发音？

和 Grafana 对应 graphs、Loki 对应 logs、Tempo 对应 traces 一样，我们知道指标项目的名字必须以 M 开头。至于 [Mimir](https://en.wikipedia.org/wiki/M%C3%ADmir) 这个具体的名字，原因和我们把 Grafana 拼成带「f」的形式一样：我们的斯堪的纳维亚根源。

我们把它读作 [/mɪ’mir/](https://itinerarium.github.io/phoneme-synthesis/?w=/m%C9%AA'mir/)。

## 为什么 Grafana Mimir 从 2.0 开始发布？

我们把 Grafana Mimir 2.0 看作 Cortex 1.x 系列的自然延续。

Grafana Mimir 具备 2.x 版本应有的韧性和扩展性。Grafana Mimir 支撑着 Grafana Cloud Metrics 和 Grafana Enterprise Metrics，而且已经运行数月。从单人组织到最大的银行和保险公司，我们都在用这套代码库，以本地部署和云端 as-a-service 两种形式交付服务。

在让 Grafana Mimir 更易运维的过程中，我们移除了大量以前必需的配置项、改变了默认值、增强了自动化自助运维，并新增了许多特性。其中一些变更是破坏性的（褒义），因此按照[语义化版本规范](https://semver.org/)，必须发布一个新的主版本。

## 我可以自己运行 Grafana Mimir 吗？别人能用 Grafana Mimir 提供 Prometheus as a Service 吗？

Grafana Mimir 是一个 AGPLv3 许可的项目，所以只要你遵守许可证条款，就可以出于任何目的使用它。

## 选择 AGPLv3 会如何影响 Mimir 的采用？

我们在 Grafana Mimir 上做的「让它更易上手、更易运维」的工作，加上在配置和文档上的投入，会大幅提升采用率。Grafana Mimir 的安装和维护比 Cortex 一直以来的体验都简单得多。

我们不认为许可证的选择会对采用产生特别的影响，无论正面还是负面。真要说的话，在[重新许可 Grafana、Grafana Loki 和 Grafana Tempo](https://grafana.com/blog/2021/04/20/grafana-loki-tempo-relicensing-to-agplv3/?pg=blog&plcmt=body-txt) 之后，我们看到采用量反而上升了。

虽然市场上对 AGPLv3 存在很多不确定性和误解，但大多数自己做过评估的公司并不介意运行 AGPLv3 许可的代码。对少数介意的公司，我们以商业许可提供 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=body-txt)，让这些用户可以在没有开源 copyleft 顾虑的情况下使用产品。

## Cortex 项目会怎么样？

从历史上看，Grafana Labs 赞助了 Cortex 的大部分工作。虽然 Grafanistas 不再被要求把 Cortex 作为本职工作，但他们欢迎在业余时间贡献——其他任何人也是如此。

Cortex 项目的未来取决于 Cortex 项目的维护者。我们坚信开源项目的成员是个人，而不是公司。因此，Grafanistas 可以继续担任 Cortex 或任何其他项目的维护者。如果维护者选择卸任，那是他们个人的决定。

我们已经尽最大努力为 Cortex 的未来成功做了安排。就在几个月前，Cortex 的所有维护者都还在 Grafana Labs 工作。我们努力引入了新的 Cortex 维护者。截至今天，Cortex 有三位非 Grafana Labs 的维护者。

## 这对 Prometheus 项目意味着什么？

Cortex 一直是独立于 Prometheus 的项目，维护者和治理是分开的（虽有一定重叠）。Prometheus 由一大群人维护，其中许多是独立开发者，另一些则供职于众多不同的组织。许多 Grafanistas 为 Prometheus 贡献代码，而分叉并重新许可 Prometheus 对我们、对更广泛的社区都没有意义。我们没有任何这样做的打算。

真要说的话，我们正在增加对 Prometheus 的总投入。过去我们就把 Cortex 的改动上游到 Prometheus，也已经把 GEM/GCM 的改动上游化，还有若干 PR 正在流程中，未来会继续这样做。（见[这些 PR](https://github.com/prometheus/prometheus/pulls?q=is%3Apr+author%3Apracucci+is%3Aclosed)、[这些](https://github.com/prometheus/prometheus/pulls?q=is%3Apr+author%3Areplay+is%3Aclosed+)、[这些](https://github.com/prometheus/prometheus/pulls?q=is%3Apr+author%3Acolega+is%3Aclosed+)，以及[这些](https://github.com/prometheus/prometheus/pulls?q=is%3Apr+author%3Agotjosh+is%3Aclosed+)。）

## 其他项目（比如 Prometheus 或 Thanos）能复用 Grafana Mimir 的代码吗？

把代码从 Apache 2.0 改成 AGPLv3 总是可能的，反过来则不行，除非得到版权持有者的批准。其他项目要使用 Mimir 里的代码，就必须同样采用 AGPLv3 许可。

## dskit 是什么，它与 Grafana Mimir 是什么关系？

[dskit](https://github.com/grafana/dskit) 是一个用于构建分布式系统的 Golang 库，采用 Apache 2.0 许可。它包含许多最初来自 Cortex 的有用数据结构和算法。我们启动这个项目，是为了把 Grafana Loki 和 Grafana Tempo 从 Cortex 中解耦出来，这样这两个项目的维护者就能更多地参与 dskit 的维护。Grafana Mimir 使用了 dskit 项目。

我们曾希望 Cortex 能获得我们对 dskit 做的所有未来改进，并已把代码从 Cortex 迁移到那里。在社区对此表达担忧之后，我们回退了所有改动。

## 这对 Grafana Cloud 和 Grafana Enterprise Metrics 的用户意味着什么？

Grafana Cloud Metrics 和 Grafana Enterprise Metrics 已经基于 Grafana Mimir 运行数月。随着 Grafana Mimir 的发布，我们产品的客户现在能看到更多内部机制——例如，我们是如何做到如此出色的性能的。

Grafana Cloud 基于 Grafana Mimir 的最新代码持续发布。即将发布的 Grafana Enterprise Metrics 2.0 基于 Grafana Mimir 2.0，并在其上叠加我们的企业特性。今后，Grafana Mimir 和 Grafana Enterprise Metrics 将同时发布。

## 我们如何决定一个特性是加进 Grafana Mimir 还是加进 Grafana Enterprise Metrics？

Grafana Cloud Metrics 和 Grafana Enterprise Metrics 中不属于 Grafana Mimir 的特性，面向的是有着特定需求（如认证、报表、细粒度访问控制）的超大型组织。原则上，我们尽量绝不用产品里的「更好」版本整体替换开源项目中的组件或特性；我们产品中的特性往往是纯增量的。

## 我们会接受外部贡献者甚至外部维护者参与 Grafana Mimir 吗？

会。事实上，我们鼓励所有想贡献的人参与进来。Grafana Mimir 是一个真正的开源项目，拥有经 OSI 批准的许可证，推崇用户自由，并自带[治理规则](https://github.com/grafana/mimir/blob/main/GOVERNANCE.md)和[维护者名单](https://github.com/grafana/mimir/blob/main/MAINTAINERS.md)。Grafana Labs 的大多数其他项目都有外部维护者和团队成员。[Grafana Mimir 社区会议](https://docs.google.com/document/d/1E4jJcGicvLTyMEY6cUFFZUg_I8ytrBuW8r5yt1LyMv4/edit)在每月最后一个周四 14:30 UTC 举行；3 月 31 日的第一场欢迎参加！

## 如果我选择 Grafana Mimir，会被锁定吗？将来有哪些迁出的选择？

我们的前提是：社区和客户选择我们的项目与产品，是因为它们足够好，而不是因为别无选择、或者负担不起迁走的代价。因此，我们拥抱开源技术和开放标准，以避免锁定。

我们努力确保 Mimir 100% 兼容 PromQL，这样你就不会因为 Mimir 私有扩展而被锁定。我们使用与 Prometheus TSDB 相同的磁盘格式，让你可以轻松迁移到任何其他兼容 Prometheus TSDB 的项目。像可扩展 compactor 这类特性依赖分片的 TSDB block，目前没有其他项目支持，但把这些 block 合并到一起是可行的。

我们还确保 100% 兼容 Prometheus remote write，让你可以把指标发往任何兼容 Prometheus remote write 的解决方案。

## 这一切真的只是为了超大规模云厂商吗？

不是。我们与 Amazon、Azure、Alibaba、Tencent 等都有很好的合作关系。Mimir 的发布，是我们去年开启的那段旅程的成果——打造一套 AGPL 许可的「LGTM」栈：Loki、Grafana、Tempo，以及现在的 Mimir。

*想了解更多，请阅读 [Grafana Mimir 发布公告](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=blog&plcmt=body-txt)，并报名参加 4 月 26 日的网络研讨会：[Grafana Mimir 入门——可扩展到 10 亿指标以上的开源时间序列数据库](https://grafana.com/go/webinar/intro-to-grafana-mimir?pg=blog&plcmt=body-txt)。*

---

## 总结

- **分叉是许可约束下的唯一解**：CNCF 章程要求 Apache 2.0，而 Grafana Labs 想开源的能力不愿意再以 Apache 2.0 发布，AGPLv3 是同时满足「开源」与「可持续商业」的交集。
- **Mimir 2.0 的版本号是语义化版本的结果**：配置项删除、默认值变更、遗留引擎移除，都是明确的破坏性变更，按 SemVer 必须升主版本。
- **对 Cortex 是「放手」而非「抛弃」**：公司层面停止投入，个人层面继续欢迎贡献，并已引入 3 位外部维护者，把项目的治理权交回社区。
- **对 Prometheus 是加深而非疏远**：Cortex 与 Prometheus 从来是两个项目，Grafana Labs 反而在增加上游 PR 的投入；分叉 Prometheus「对谁都没意义」。
- **锁定风险被有意压低**：PromQL 100% 兼容、remote write 100% 兼容、磁盘格式与 Prometheus TSDB 一致，即使分片 compactor 是独有能力，block 仍可合并迁出。
- 一句话：这是一次「用许可证换可持续性」的公开决策说明，而不是一次技术发布——技术细节在公告里，取舍逻辑在这里。
