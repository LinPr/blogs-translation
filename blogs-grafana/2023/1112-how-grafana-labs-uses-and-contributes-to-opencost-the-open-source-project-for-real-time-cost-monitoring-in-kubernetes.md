# Grafana Labs 如何使用并贡献 OpenCost 这个 Kubernetes 实时成本监控开源项目

> 原文标题：How Grafana Labs uses and contributes to OpenCost, the open source project for real-time cost monitoring in Kubernetes
> 原文链接：https://grafana.com/blog/how-grafana-labs-uses-and-contributes-to-opencost-the-open-source-project-for-real-time-cost-monitoring-in-kubernetes/
> 发布日期：2023-02-03

---

## 核心要点

- OpenCost 由 Kubecost 开发、2022 年成为 CNCF sandbox 项目，把 Kubernetes 成本拆解到 node、persistent volume 与 load balancer 三个维度。
- Grafana Labs 用它替换了原先按云厂商固定单价估算 vCPU/内存成本的做法，改用 OpenCost 提供的指标区分 on-demand 与 Spot VM。
- 按文中的对比查询，Normal VM 上旧口径存在接近 10% 的系统性高估，Spot VM 的偏差则在 -10% 到 +50% 之间大幅波动。
- Grafana Cloud 每个集群各跑一份 OpenCost，统一写进同一个 Grafana Mimir，再用 prom-label-proxy 做租户过滤，避免每实例一套存储后端。
- Grafana Labs 贡献的第一个 PR 是暴露 `build_info` 指标，并已实现查询的 step 对齐（PR 1473）来降低 Mimir 读延迟。
- 迁移中曾把 Mimir 的读延迟压到内部 SLO 之下，根因是 OpenCost 的查询未按 step 对齐，导致缓存命中率下降。

## 导读

这篇文章是「用户 + 贡献者」双视角：先说 Grafana Labs 为什么在生产里用 OpenCost（成本口径更准、多集群一套后端），再说它打算往项目里贡献什么（可观测性、易用性、性能）。中间那段「查询未对齐 step 导致 Mimir 读延迟劣化」的排查，是全文最具体的技术细节，也顺带解释了 LGTM 栈里一项常用的性能技巧。对正在做 Kubernetes 成本归属的团队，这篇可以当作一份实践参照。

---

越来越多的团队把 Kubernetes 采纳为标准容器编排技术，但成本洞察却是缺失的。团队常常不知道自己花了多少钱、钱花在组织里的哪个部分、又是什么在推动基础设施成本上升。OpenCost 通过为 Kubernetes 工作负载带来实时成本监控来缓解这个问题，它的方案同时包含一套开放规范和一份开源项目。

[OpenCost](https://www.opencost.io/) 是一个[开源成本监控工具](https://github.com/opencost/opencost)，提供对当前与历史 Kubernetes 支出和资源分配的可见性。它最初由 [Kubecost](https://www.kubecost.com/) 开发，2022 年作为新的 [CNCF sandbox 项目](https://www.cncf.io/projects/opencost/)发布。OpenCost 让你可以度量 Kubernetes 部署的基础设施支出，并把成本拆解到 node、persistent volume 和 load balancer。

「我们把 OpenCost 开发成 Kubernetes 社区的一个开源标准，用来获得更好的实时成本可见性，」Kubecost 联合创始人兼 CEO Webb Brown 说。「我们的目标是让用户能快速完成部署、生成成本洞察，同时受益于一种标准化的成本监控方式。」

在理解 Kubernetes 云支出、提升效率方面，OpenCost 已经成为 Grafana Labs 的重要资源。这也是我们最近作为贡献伙伴加入 OpenCost 社区的原因。从去年末我们的第一个 commit 落地至今，我们已开始为全职工程师拨出工作时间来修 bug、做特性，目标是成为 maintainer。

「看到 Grafana Labs 团队如此充分地使用 OpenCost，我们非常兴奋，」Brown 说，「也期待与他们一起把项目推得更远。」

## Grafana Labs 如何使用 OpenCost

在 Grafana Labs，有两个具体场景是 OpenCost 改善了我们成本可观测性的。

### 1. 更准确地洞察 vCPU 与内存成本

过去，vCPU 和内存我们一直用云厂商的固定资源标价，而这些价格在厂商之间、区域之间差异极大。现在我们用 OpenCost 提供的指标来区分 on-demand（「normal」）与 Spot VM，从而得到更准确的资源成本报表。值得一提的是，我们在成本可观测性上的改进对其他团队也有帮助。平台工程团队用它提升了 Grafana 仪表盘的准确性与历史/未来趋势；服务工程团队用它改进并对齐各自的努力方向，以降低总拥有成本（TCO）。

> 💡 **译注**：为什么这件事重要？Kubernetes 的成本归属本质上是「把账单按资源用量摊到工作负载上」，而摊销系数取决于单价。如果用固定标价去乘实际用量，Spot 实例（通常打很大折扣、但会被随时回收）的成本就会被严重高估，而且高估幅度随实例类型剧烈变化——这正是文中下面那组查询要度量的误差。

上面这个查询展示了在所有生产集群上，手工硬编码的 CPU+内存成本与 OpenCost 提供的数据之间的误差百分比，按 VM 类型排序：

- 绿色代表 Normal VM：如果用手工硬编码而非 OpenCost 的数据，存在接近 10% 的系统性「多算」
- 黄色代表 Spot VM：在 -10% 到 +50% 之间大幅波动

### 2. 监控多集群架构的成本

我们在 Grafana Cloud 的每个集群里都部署了 OpenCost，统一写入单个 Grafana Mimir 实例。OpenCost 在设计上预期它的存储与部署具有相同的范围（scope）。我们部署了 [prom-label-proxy](https://github.com/prometheus-community/prom-label-proxy) 来做过滤与子集划分，让每个 OpenCost 实例只看到它预期能看到的数据。这样利用 Grafana Mimir，不仅避免了为每个 OpenCost 实例跑一套后端的开销，还能在整个集群舰队范围内做查询。

整体结构如下：

![多集群成本采集：每个集群的 OpenCost 把各自的成本指标写进共享的 Grafana Mimir；查询时由 prom-label-proxy 按 __name__ / cluster 等标签裁剪，把单个实例该看的数据喂回去，从而在一个后端上支撑全舰队查询。](/images/posts/grafana/1112-how-grafana-labs-uses-and-contributes-to-opencost-the-open-source-project-for-real-time-cost-monitoring-in-kubernetes/01-multi-cluster.svg)

## Grafana Labs 将如何贡献 OpenCost 开源项目

我们确定了三个初始重点方向：

### 1. 可观测性

OpenCost 已成为 Grafana Labs 成本可观测性栈的核心部分。我们需要了解我们这一批 OpenCost Pod 的运行状况。作为可观测性领域的领先者之一，我们正在把当前所有最佳实践应用到 OpenCost 上。[我们贡献的第一个改动](https://github.com/opencost/opencost/pull/1577)是暴露业界标准的 [build_info 指标](https://www.robustperception.io/exposing-the-software-version-to-prometheus/)。下一步是暴露常见的运维指标，用来跟踪 OpenCost 的健康状况与性能。基于这些工作，我们可以发布 Grafana 仪表盘、告警规则等等。是的，我们还计划基于这项工作发布一个 Grafana Cloud 集成。

### 2. 易用性

如前所述，Grafana Labs 的 OpenCost 部署并没有遵循它的设计假设；出于效率考虑，我们只用了一个后端。如上所述，我们的变通方案是使用 [prom-label-proxy](https://github.com/prometheus-community/prom-label-proxy)。我们想通过几种方式让别人更容易搭起类似的部署：

- 让 OpenCost 支持多集群部署。
- 开源用于多集群部署的 [jsonnet](https://jsonnet.org/) 库。
- 记录如何为多集群 OpenCost 编写查询与 recording rules。

### 3. 性能

当我们把 OpenCost 推广到所有运行 Grafana Cloud 的生产集群时，我们经历了 Mimir 读延迟劣化到内部 [SLO](https://grafana.com/blog/2022/04/18/service-level-objectives-how-slos-have-changed-the-business-of-observability/?pg=how-grafana-labs-uses-and-contributes-to-opencost-the-open-source-project-for-real-time-cost-monitoring-in-kubernetes&plcmt=in-text) 之下的情况。根因在于 OpenCost 的查询没有按 step 对齐。当一个[查询](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/?pg=how-grafana-labs-uses-and-contributes-to-opencost-the-open-source-project-for-real-time-cost-monitoring-in-kubernetes&plcmt=in-text)的起止时间能被 step 整除时，它就是 step 对齐的。step 对齐能带来更多、更好的缓存，从而降低后端负载。这是我们构建 Grafana LGTM 栈时所采用的众多性能技巧之一。我们也在 [OpenCost 里实现了它](https://github.com/opencost/opencost/pull/1473)。随着用量扩大、以及我们让 OpenCost 更加可观测，我们会继续改进它的性能与资源利用率。

## 进一步了解并上手 OpenCost

想开始使用 OpenCost 与成本可观测性，可以在 [GitHub](https://github.com/opencost) 上找到 OpenCost 代码，并查看 [OpenCost 文档](https://www.opencost.io/docs/)。

有兴趣加入 OpenCost 社区吗？先访问 [OpenCost](https://opencost.io) 网站，然后在 [CNCF Slack](https://slack.cncf.io/) 里加入 #opencost 频道。你也可以订阅 [OpenCost 邮件列表](https://groups.google.com/g/opencost-community)，或者添加 [OpenCost 社区日历](https://calendar.google.com/calendar/embed?src=c_c0f7q56e5eeod3j89bb320fvjg%40group.calendar.google.com&ctz=America%2FLos_Angeles)并参加工作组会议。我们在那里也能见到你。:)

---

## 总结

- **成本准不准，取决于单价怎么来**：固定标价在 Spot 场景下会失真，而 OpenCost 用实际计费维度给指标打标，误差从「-10% 到 +50% 的漂移」收敛到可解释的范围。
- **多集群不必多后端**：用一个 Mimir 承载整个舰队的成本指标、再用 prom-label-proxy 做范围隔离，换来的是跨集群查询能力，省下的是每实例一套存储的运维成本。
- **step 对齐是个便宜的优化**：查询的起止时间能被 step 整除，缓存命中率就会上升，后端负载随之下降——这条经验可以搬到任何 Prometheus 兼容后端。
- **搭在别人的设计假设之外，要准备付出代价**：Grafana Labs 的单后端方案虽然更高效，却触发了延迟问题，也正因此把「多集群支持」列为要回馈给上游的方向。
- 适用边界：OpenCost 给出的是**分摊估算**，依赖云厂商的价格数据与 workload 的资源请求；它不替代账单本身，而是把账单翻译成可归因的成本。
- 一句话：OpenCost 解决的不是「省钱」，而是「知道钱花在哪」——先有归因，才谈得上优化。
