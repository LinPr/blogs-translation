# 视频：不到 4 分钟迁移到 Grafana Mimir

> 原文标题：Video: How to migrate to Grafana Mimir in less than 4 minutes
> 原文链接：https://grafana.com/blog/video-how-to-migrate-to-grafana-mimir-in-less-than-4-minutes/
> 发布日期：2022-04-26

---

## 核心要点

- 演示里的源集群是自监控的小型 Kubernetes 集群，Cortex 上约 **57,000 条 active series**；迁移后 Mimir 接管，同时成为 dashboard 的后端。
- 迁移用 Jsonnet 工具生成 YAML（Mimir 版本的工具就在 [grafana/mimir](https://github.com/grafana/mimir) 仓库里），一次铺开 pods、queriers、gateways、ingesters 全套组件。
- 整个过程强调**无中断、无停机**：Cortex 先继续渲染 dashboard，Mimir 就绪后再切换为后端。
- 除了这条视频，Mimir 视频系列还有「Introducing Grafana Mimir」与「Getting started with Grafana Mimir」两集，构成从介绍到上手的连续路径。
- 官方文档分别提供两条迁移路径：[从 Cortex 迁移](https://grafana.com/docs/mimir/latest/migration-guide/migrating-from-cortex/)，以及[从 Thanos 或 Prometheus 迁移](https://grafana.com/docs/mimir/latest/migration-guide/migrating-from-thanos-or-prometheus/)。
- 4 月 26 日还有一场免费的「Intro to Grafana Mimir」网络研讨会，会演示 query sharding 与 Mimir 的两阶段 compactor。

## 导读

这篇是视频教程的导流短文，但里面藏了三个对迁移决策有用的信号：源系统的真实规模（57,000 条 active series）、迁移工具链的形态（Jsonnet 生成 YAML，一次性铺开全部组件），以及「无停机」到底靠什么保证。演示里 Cortex 全程在线，Mimir 就绪之后才把 dashboard 的后端换过去——这是读路径切换，不是数据搬迁。如果你正打算把 Prometheus 或 Cortex 上的指标搬到 Mimir，可以先从它给出的迁移入口文档里挑一条匹配自己源系统的路径。

---

自从我们发布 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)——世界上最具扩展性、性能最好的[开源时序数据库](https://github.com/grafana/mimir)——以来，我们已经[回答了很多关于这个最新开源项目的问题](https://grafana.com/blog/2022/03/30/qa-with-our-ceo-about-grafana-mimir/?pg=blog&plcmt=body-txt)，其中还包括它该怎么念。（一起来：[/mɪ’mir/](https://itinerarium.github.io/phoneme-synthesis/?w=/m%C9%AA%27mir/)。）

我们还梳理了如何把 Grafana Mimir 扩展到 [10 亿条 active series](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=blog&plcmt=body-txt)。此外，我们将在 4 月 26 日举办一场免费的[「Intro to Grafana Mimir」网络研讨会](https://grafana.com/go/webinar/intro-to-grafana-mimir/?pg=blog&plcmt=body-txt)，届时会展示 query sharding 与 [Mimir 的两阶段 compactor](https://grafana.com/blog/2022/04/19/how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series/?pg=blog&plcmt=body-txt)等前沿特性。

但把指标真正迁移到 Grafana Mimir 到底有多容易？在这支[「Migrating to Grafana Mimir」](https://www.youtube.com/watch?v=aaGxTcJmzBw)视频教程里——它属于我们的 Grafana Mimir 视频系列，同系列还有[「Introducing Grafana Mimir」](https://www.youtube.com/watch?v=ej9y3KILV8g)和[「Getting started with Grafana Mimir」](https://www.youtube.com/watch?v=pTkeucnnoJg)——我们会演示如何在不到 4 分钟内完成迁移！

> 💡 **译注**：这里的「4 分钟」是视频时长，不是迁移耗时。真正让迁移显得这么快的原因是 **Jsonnet 一次性生成整套 YAML**：Mimir 由 distributor、ingester、querier、query-frontend、store-gateway、compactor 等多个组件构成，手写这些组件的部署清单既容易漏、又难保持一致；把组件拓扑写进 Jsonnet，改一个参数就能整体重新生成，这才是「几分钟铺开全套」的前提。生产环境还要额外把切换窗口与回滚方案纳入计划。

这次演示的路径可以拆成四步：

![迁移并不搬数据，而是先让 Mimir 与 Cortex 并存：Jsonnet 渲染出 Mimir 全套组件的 YAML 并 apply 到集群，Mimir 就绪后再把 dashboard 的读取路径从 Cortex 换成 Mimir，切换过程中旧后端一直在线。](/images/posts/grafana/909-video-how-to-migrate-to-grafana-mimir-in-less-than-4-minutes/01-migration-steps.svg)

在这次演示里，我们将从 Cortex 迁移——它跑在一个自监控的小型 Kubernetes 集群上，约 57,000 条 active series。一开始由 Cortex 渲染 dashboard，迁移之后，Mimir 也会成为这些 dashboard 的后端。只需几分钟，我们就会展示如何用一个简单的 Jsonnet 工具生成 YAML（该工具的 Mimir 版本[可在 Grafana Mimir 仓库中获取](https://github.com/grafana/mimir)）来铺开 Mimir——包括 pods、queriers、gateways、ingesters 全套组件——且不中断、不停机。

想了解更多从 Cortex 迁移的信息，请参阅文档中的[从 Cortex 迁移指南](https://grafana.com/docs/mimir/latest/migration-guide/migrating-from-cortex/?pg=blog&plcmt=body-txt)。

如果你想从另一种部署迁移过来，请参阅我们的[从 Thanos 或 Prometheus 迁移文档](https://grafana.com/docs/mimir/latest/migration-guide/migrating-from-thanos-or-prometheus/?pg=blog&plcmt=body-txt)。

## 进一步了解 Grafana Mimir

迫不及待想自己搭一套 Grafana Mimir 试试？请参阅我们的[「Play with Grafana Mimir」教程](https://grafana.com/tutorials/play-with-grafana-mimir/?pg=blog&plcmt=body-txt)，了解如何上手 Mimir。更多信息也请参阅 [Grafana Mimir 文档](https://grafana.com/docs/mimir/latest/?pg=blog&plcmt=body-txt)。

如果你对 Grafana Mimir 有任何问题或反馈，欢迎加入 [Grafana Mimir 讨论区](https://github.com/grafana/mimir/discussions)。你也可以考虑参加每月的 [Grafana Mimir 社区电话会](https://docs.google.com/document/d/1E4jJcGicvLTyMEY6cUFFZUg_I8ytrBuW8r5yt1LyMv4)。

我们也始终欢迎你的反馈，可以通过 Grafana Labs 社区 Slack 的 [#mimir 频道](https://slack.grafana.com/?pg=video-how-to-migrate-to-grafana-mimir-in-less-than-4-minutes&plcmt=in-text)分享。

*Grafana Cloud 是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **先确认源规模**：演示里的 57,000 条 active series 属于小规模集群，实际生产迁移前应先对照自己的 active series 与 query 负载评估组件规格。
- **迁移入口按源系统选**：从 Cortex 来走 Cortex 迁移指南，从 Thanos 或 Prometheus 来走另一条路径，两条路径的切换语义不同，不要混用。
- **工具链是 Jsonnet 生成 YAML**：Mimir 组件多、彼此有依赖顺序，靠手写清单维持一致性很难，用 Jsonnet 才能整体重生成、整体回滚。
- **「无停机」靠顺序而非魔法**：先让原系统继续服务（Cortex 渲染 dashboard），Mimir 起来后再切后端，本质是后端切换而不是数据搬迁。
- **这条视频是入口而非全部**：想深入 query sharding、两阶段 compactor 这类扩展性设计，需要配合同系列的另两支视频与官方文档一起看。

一句话概括：4 分钟演示的是部署速度，真正需要提前规划的是规模评估与切换顺序。
