# Grafana 与 Microsoft Azure

> 原文标题：Grafana and Microsoft Azure
> 原文链接：https://grafana.com/blog/grafana-and-microsoft-azure/
> 发布日期：2017-11-11

---

## 核心要点

- Grafana Labs 发布官方 **Azure Monitor 数据源插件**（`grafana-azure-monitor-datasource`），这是 Grafana 第 43 个数据源，当时处于 preview 阶段。
- 插件按需直接调用 Azure metrics API，不需要把指标 ETL 到别处，避免了搬运数据的成本与运维负担——这是它与当时其他 Azure 集成方案的关键差异。
- 插件由 Microsoft Azure 团队与 Grafana Labs 的 Daniel Lee 合作完成，可装进自托管 Grafana 或 GrafanaCloud。
- 同一时间 Azure 团队在自己的博客宣布了这次合作，并上架 Grafana 到 Azure Marketplace。

## 导读

这篇短文回答的是一个很具体的问题：Azure 上的指标要怎么进 Grafana，以及为什么这次是「直查」而不是「导出」。作者用自己大学时代对微软「反开源」的印象作引子，说明 Azure 团队在指标与可观测性上的思路是互操作、让数据好消费，这与 Grafana「把全部时序数据汇到一处」的目标正好对上。结论是官方插件落地：不用建 ETL 管道，面板发出查询时插件才去敲 Azure Monitor。读完你会知道这个插件的位置、安装途径，以及它为什么值得在 preview 阶段就试用。

---

## Grafana 发布 Microsoft Azure 数据源

微软已经是一家全新的公司了。还在念大学的时候，我记得他们曾激烈地反对 Linux，Steve Ballmer 甚至把开源称作「癌症」。而近几年，我带着惊讶与钦佩看着他们的一些动作和公告。尤其让我印象深刻的是 Azure 的崛起，以及他们如何开始拥抱开源与开放标准。

几个月前，我们有机会和 Azure metrics 团队聊了聊，他们分享了在指标与可观测性方面的一些策略和愿景。他们关心的核心是互操作性——让数据易于消费，只要对客户最好就行。

Grafana Labs 团队很快意识到双方高度一致：我们都希望帮 Azure 用户把有价值的指标带进 Grafana。在那里，这些指标可以和其他数据统一起来，从而获得完整的理解。

短短几个月之后，我们现在有了一个官方的 [Azure metrics 数据源](https://grafana.com/plugins/grafana-azure-monitor-datasource?utm_source=blog&utm_campaign=azure_article&pg=grafana-and-microsoft-azure&plcmt=in-text)。其他与 Azure 集成的方案通常要求你把数据全部 ETL 出去，并承担随之而来的痛苦和成本。而这个插件只是按需直接与 Azure metrics 对话。

> 💡 **译注**：「按需直查」与「ETL 导出」的差别不只是省一条管道。ETL 方案意味着你有一份指标的**副本**，它天然滞后于源端，采样粒度、聚合口径、乱序写入都要自己兜；一旦 Grafana 里做的面板和 Azure 门户里看到的数不一致，排查成本会落到「到底哪一层的口径错了」上。直查把这个问题消掉了——面板刷新的那一刻才发请求，看到的就是 Azure 此刻的值。代价是每次刷新都要走一次远端 API，受 API 限流与延迟约束，所以它适合做诊断型面板，不适合高频刷新的长期趋势看板。

![两条路径的对比：本插件在面板查询时才调用 Azure Monitor metrics API，数据不落地；ETL 方案则要先建一条拉取—转换—写入的管道，Grafana 查的是副本。](/images/posts/grafana/059-grafana-and-microsoft-azure/01-azure-data-path.svg)

这个插件是 Microsoft Azure 团队与 Grafana Labs 的 Daniel Lee 合作的成果。它是 preview 版本，也就是说，一段希望会有丰硕成果的旅程才刚刚开始。我们很希望听到你的反馈，来帮助塑造后续的开发。这个插件可以安装到你的自托管 Grafana 或 GrafanaCloud 中——安装说明见[插件页面](https://grafana.com/plugins/grafana-azure-monitor-datasource/installation?utm_source=blog&utm_campaign=azure_article&pg=grafana-and-microsoft-azure&plcmt=in-text)。如果你想再深入一点、弄清各部分是怎么串起来的，[可以看看文档](https://docs.microsoft.com/en-us/azure/monitoring-and-diagnostics/monitor-send-to-grafana)。

Azure 团队也在他们的[博客](https://azure.microsoft.com/en-us/blog/monitor-azure-services-and-applications-using-grafana/)上宣布了这次合作，以及 Grafana 在 [Azure Marketplace](https://azuremarketplace.microsoft.com/en-us/marketplace/apps/grafana-labs.grafana_oss) 上的可用性。

在 Grafana Labs，我们对「把你**所有**的时序数据汇聚到一起，无论它住在哪里」这件事是极其认真的。Azure 数据源插件是我们不断扩大的目录里的第 43 个数据源，我相信它会受到用户的热烈欢迎！

---

## 总结

- **这次发布的实质是一个数据源，而不是一个新功能**：Grafana 本身没变，变的是它多了一条直通 Azure Monitor 的取数通道，且被官方维护。
- **选择直查的边界要清楚**：省掉 ETL 与副本存储的同时，把压力转移到 Azure API 的限流与每次刷新的往返延迟上；高频、长时间跨度的看板仍需评估。
- **preview 意味着接口与行为可能变**：2017 年的这个版本是旅程起点，作者明确在征集反馈，生产使用要留出升级与回归的空间。
- **「43 个数据源」是当年的定位坐标**：它说明 Grafana 的护城河在「把异构数据源接进来统一查询」，而不是自建存储。
- 一句话：Azure 指标不再需要先搬出来才能看，这是这篇公告真正的价值主张。
