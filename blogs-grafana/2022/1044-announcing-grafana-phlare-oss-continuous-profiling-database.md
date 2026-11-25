# 发布 Grafana Phlare：面向大规模持续 profiling 的开源数据库

> 原文标题：Announcing Grafana Phlare, the open source database for continuous profiling at massive scale
> 原文链接：https://grafana.com/blog/announcing-grafana-phlare-oss-continuous-profiling-database/
> 发布日期：2022-11-03

---

## 核心要点

- Grafana Phlare 是面向持续 profiling 数据的开源后端，在纽约 ObservabilityCON 现场发布，采用与 Loki、Tempo、Mimir 相同的设计原则：水平可扩展 + 对象存储。
- 只用一个二进制即可安装，无额外依赖（对齐 Prometheus 的部署体验）；支持 Amazon S3、Google Cloud Storage、Azure Blob、OpenStack Swift 及任意 S3 兼容存储。
- 原生多租户与隔离，一套数据库可服务多个独立团队或业务单元。
- 同期为 Grafana 新增**火焰图 panel**，并同时发布 Phlare 与 Parca 两个数据源插件；加上已有的 Pyroscope 插件，Grafana 里能可视化三种 profiling 数据库的数据。
- 路线图三项：优化查询路径以支持更久远的历史数据、扩展 Grafana Agent 采集并上报 profile、用 eBPF 实现免插桩 profiling。
- 持续 profiling 被称为继 metrics、logs、traces 之后的「可观测性第四支柱」。

## 导读

Grafana Labs 为什么要再造一个数据库？答案藏在文章的两段自述里：一是他们在自己的 LGTM 栈上排障时确实需要 profiling（Mimir 慢查询、Grafana OOM 崩溃），二是调研之后没找到满足其规模、可靠性、性能要求的开源方案。于是 Phlare 沿着 Loki / Tempo / Mimir 已被验证的路线走：写入内存缓冲、长期数据全部落对象存储、单二进制部署、原生多租户。对读者来说，本文的价值不只是「又多了一个 profiling 后端」，而是它把 profiling 从「事后手工抓一次」推进到「像指标一样长期留存、按时间段回查」，并借助火焰图 panel 与既有信号对齐。

---

今天在纽约的 [ObservabilityCON](https://grafana.com/blog/2022/11/02/observabilitycon-2022-announcements) 上，我们发布了一个新的持续 profiling 数据开源后端：[Grafana Phlare](https://github.com/grafana/phlare)。我们很高兴把这个水平可扩展、高可用的数据库分享给开源社区——同时带来的还有 [Grafana](https://grafana.com/oss/grafana) 中用于可视化 profiling 数据的全新[火焰图 panel](https://grafana.com/docs/grafana/next/panels-visualizations/visualizations/flame-graph/)——帮你用持续 profiling 理解应用性能、优化基础设施开销。

## 什么是持续 profiling？

这个概念很有价值：profiling 帮你理解程序的资源使用情况，进而帮你优化性能与成本。但向分布式、云原生架构的迁移让这件事变复杂了，于是有了持续 profiling 的需求：在整个计算基础设施上按固定间隔自动采集资源使用信息，再压缩、以时间序列数据的形式存储。这样你就能看到随时间的变化，并放大到与某段关注时间相匹配的 profile——比如在利用率最高的那段时间里，CPU 时间花在了哪里。

下图是持续 profiling 的数据链路，Phlare 补的是中间「压缩为时序 + 长期存储」这两步：

{{< figure src="/images/posts/grafana/1044-announcing-grafana-phlare-oss-continuous-profiling-database/01-pipeline.svg"
    caption="持续 profiling 链路：定期采集 → 压缩为时序 → 长期存储 → 按时间段查询 → 火焰图下钻；Phlare 负责把 profile 变成可长期查询的时序数据。" >}}

就其带来的价值而言，持续 profiling 被称为[可观测性的第四支柱](https://grafana.com/blog/2019/05/27/grafana-labs-at-kubecon-what-is-the-future-of-observability/)（在 metrics、logs、traces 之后）。

在 Grafana Labs，我们最初是想用持续 profiling 来理解支撑 [Grafana Cloud](https://grafana.com/products/cloud/) 的那些软件的性能，包括 [Grafana Loki](https://grafana.com/oss/loki/)、[Grafana Mimir](https://grafana.com/oss/mimir/)、[Grafana Tempo](https://grafana.com/oss/tempo/) 和 [Grafana](https://grafana.com/oss/grafana/)。比如 Mimir 里某个慢查询触发了告警，我们可能会用 profiling 来判断这个查询在 Mimir 代码库里把时间花在了哪里；如果看到 Grafana 反复因为内存不足而崩溃，我们会看内存 profile，确认崩溃前那一刻是哪个对象吃掉了最多内存。

虽然已有一些用于存储和查询持续 profiling 数据的开源项目，但调研之后我们发现，很难找到一个能满足 Grafana Labs 所需规模的持续 profiling 在扩展性、可靠性和性能上要求的方案。在一次[全公司 hackathon](https://grafana.com/blog/2022/06/17/inside-grafana-labs-hackathons-how-they-work-and-what-projects-ended-up-on-the-product-roadmap/) 上，一组工程师做的项目展示了 profiling 数据与 metrics、logs、traces 打通后的价值，这进一步推动了我们把持续 profiling 铺到所有环境的意愿。

于是我们决定动手，为持续 profiling 遥测数据做一个数据库，沿用那些让我们的其他开源可观测性后端——Loki、Tempo 和 Mimir——如此成功的设计原则：水平可扩展的架构，以及对对象存储的使用。

开源是 Grafana Labs 的核心，我们希望把正在构建和正在学到的东西分享给社区。

> 💡 **译注**：为什么偏偏是「对象存储 + 单二进制 + 多租户」这三件套？因为 profiling 数据的形态很特殊：单个 profile 是几 KB 到几 MB 的样本堆栈，压缩后不算大，但乘上「每台机器每分钟一次 × 上千台 × 保留一年」就非常可观。把长期数据放对象存储，成本随实际用量线性增长而不必预先扩容；把索引和最近数据留在内存 / 本地盘，查询才够快。这套写读分离的结构与 Mimir、Tempo 完全同构，所以 Grafana Labs 能复用同一批运维经验和 S3 成本模型——这也是为什么文中反复强调「基于同样的设计原则」而不是「全新的架构」。

## 为持续 profiling 数据引入 Grafana Phlare

[Grafana Phlare](https://grafana.com/oss/phlare/) 提供水平可扩展、高可用的 profiling 数据长期存储与查询能力。它只需一个二进制即可安装，没有额外依赖，就像 [Prometheus](https://grafana.com/oss/prometheus/) 一样。由于 Phlare 使用对象存储（Amazon S3、Google Cloud Storage、Azure Blob Storage、OpenStack Swift，以及任何 S3 兼容的对象存储），你可以把需要的全部历史都存下来而不至于烧穿预算。它原生的多租户与隔离特性，让一套数据库服务多个独立团队或业务单元成为可能。

Phlare 与 Grafana 原生集成，你可以把 profiling 数据与 metrics、logs、traces 放在一起可视化，获得整个技术栈的完整视图。我们还在 Grafana 里加了[火焰图 panel](https://grafana.com/docs/grafana/next/panels-visualizations/visualizations/flame-graph/)，让你能构建 dashboard，把 profiling 数据与 Grafana 中可可视化的数百个[异构数据源](https://grafana.com/grafana/plugins/)的数据并排展示。

通过让你能把 profiling 数据与依赖的其他所有数据源放在一起看，我们相信这大幅提升了 profiling 数据的可用性。

下图对比了「按需抓一次」与「持续采集」两种模式，差别不在工具，而在能不能回答「那段时间发生了什么」：

{{< figure src="/images/posts/grafana/1044-announcing-grafana-phlare-oss-continuous-profiling-database/02-compare.svg"
    caption="按需 profiling 只能看到「此刻」，持续 profiling 把样本压成时序后可以回溯任意时间段，并与指标异常的时间点对齐。" >}}

这本质上就是我们的「大帐篷」哲学：我们希望你能把需要的所有数据汇聚到一起，不管它在哪里。所以我们很高兴地宣布，除了发布 [Phlare 的 Grafana 数据源插件](https://grafana.com/docs/grafana/next/datasources/phlare/)，我们还发布了[另一个开源 profiling 数据库 Parca 的 Grafana 数据源插件](https://grafana.com/docs/grafana/next/datasources/parca/)。两者都能在 Grafana 的 Explore 与 dashboard 体验中使用 [Grafana 新的火焰图 panel](https://grafana.com/docs/grafana/next/panels-visualizations/visualizations/flame-graph/)。有了这两个数据源，再加上 Grafana 里已有的 [Pyroscope 插件](https://grafana.com/grafana/plugins/pyroscope-panel/)，持续 profiling 社区现在可以在 Grafana 中可视化来自三种不同 profiling 数据库的数据。随着持续 profiling 的采用持续增长，我们打算在火焰图之外增加新的 panel 与可视化类型，帮用户更轻松地切分和组合 profiling 数据。

## Grafana Phlare 的下一步

Grafana Phlare 发布之后，我们很想听听你在怎样使用持续 profiling、接下来希望看到什么。在我们这边，我们正在积极改进 Phlare 的查询路径，让用户能查询更久远的 profile；同时扩展 [Grafana Agent](https://github.com/grafana/agent) 以采集并发送 profile 到 Phlare。我们还在做一件事：借助 [eBPF](https://ebpf.io/) 这类技术，让你无需对应用做插桩就能启用 profiling。

我们很期待继续为开源社区做贡献，并把我们的工程与运维经验投入到让持续 profiling 作为可观测性第四支柱真正为你所用这件事上。

试试 [Grafana Phlare](https://github.com/grafana/phlare)，看[Grafana Phlare 文档](https://grafana.com/docs/phlare/latest/)了解如何上手，也告诉我们你的想法！你可以在 Phlare 的 GitHub 仓库[开一个 issue](https://github.com/grafana/phlare/issues/new/choose)，在 [Grafana Labs 社区 Slack](https://slack.grafana.com/) 的 #phlare 频道参与讨论，或者参加我们 11 月 8 日 17:00 UTC 的第一次[社区电话会议](https://docs.google.com/document/d/18-ZhHAoFpBrxs6y7Ik2uu08AQslVJ55fJUmb9ctN3Tg/edit)。

---

## 总结

- **Phlare 是「profiling 版的 Mimir」**：不是新架构，而是把已在 Loki / Tempo / Mimir 上验证过的「内存缓冲 + 对象存储 + 多租户」套到 profiling 数据上，所以单二进制部署、支持几乎所有对象存储、保留期不设上限。
- **它解决的问题是「留不住」**：一次性抓取的 profile 只能回答「此刻」，压成时序后就能回答「CPU 最高的那段时间花在了哪个函数」——这是排障里真正需要的那个问题。
- **Grafana 侧的变化同样重要**：火焰图 panel 加上 Phlare / Parca / Pyroscope 三个数据源，意味着 profiling 数据不再是独立工具里的孤岛，可以和 metrics、logs、traces 同屏对齐。
- **注意多租户的边界**：原生多租户与隔离让一套 Phlare 服务多个团队，但隔离是逻辑层面的，容量与查询配额仍需要平台侧自己规划。
- **路线图中最值得关注的是 eBPF**：免插桩采集意味着 profiling 的接入成本从「改代码」降到「部署一个 agent」，这通常是从试点走向全量铺开的分水岭。
- **一句话**：Phlare 把 profiling 从「性能分析的辅助手段」变成了和指标一样可以长期留存、按时间回查的一等信号。
