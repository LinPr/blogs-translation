# k0rdent v1.0.0 发布：用 Kubernetes 管理超大规模分布式基础设施

> 原文标题：Announcing k0rdent v1.0.0: Manage distributed infrastructure at massive scale leveraging kubernetes
> 原文链接：https://www.cncf.io/blog/2025/08/07/announcing-k0rdent-v1-0-0-manage-distributed-infrastructure-at-massive-scale-leveraging-kubernetes/
> 发布日期：2025-08-07

---

## 核心要点

- **k0rdent v1.0.0** 发布，三大组件 `kcm` / `kof` / `ksm` 版本号统一为 1.0.0，所有组件的 **v1beta1 API 稳定**，v1alpha1 正式弃用。
- **ServiceTemplateChains** 引入 `CD / MCS → ServiceTemplateChain → ServiceTemplate` 的资源层级与版本化，支持有序、可条件化的服务升级路径（[#1433](https://github.com/k0rdent/kcm/pull/1433)）。
- **Global Values** 让变量在多个模板间复用（[#1535](https://github.com/k0rdent/kcm/pull/1535)）；**IPAM Controller** 基于 Cluster API 的 In-Cluster IPAM Provider 自动分配 IP 并更新 DNS（[#1260](https://github.com/k0rdent/kcm/pull/1260)）。
- kOF 侧的五项更新：**NVIDIA GPU 监控**仪表盘（[#257](https://github.com/k0rdent/kof/pull/257)）、API metrics 采集重构（[#259](https://github.com/k0rdent/kof/pull/259)）、日志后端切到 **VictoriaLogs 集群模式**（[#274](https://github.com/k0rdent/kof/pull/274)）、按集群用 annotation 定制 HTTP client（[#276](https://github.com/k0rdent/kof/pull/276)）、可自定义资源限额（[#263](https://github.com/k0rdent/kof/pull/263)）。
- 升级前需注意：**先备份管理集群（建议 Velero）**，并迁移到 v1beta1 的 `ClusterTemplate` / `ServiceTemplate` / `ProviderTemplate`；`victoria-logs-single` 后端被弃用。
- 已知问题包括 Grafana 仪表盘在集群部署后**最多需 60 秒**初始化、MultiClusterService 优先级冲突需人工介入、高延迟网络下 IPAM reconcile 可能延迟。

## 导读

k0rdent 把自己定位成「超级控制平面」：它不直接跑业务负载，而是管理一批集群，以及这批集群上要装的服务。v1.0.0 的意义在于把这套模型从「能用」推到「敢用在生产」——API 从 v1alpha1 升到 v1beta1 并冻结，服务升级路径第一次被显式建模，可观测性与成本（kOF）也从附加模块变成了发布主角之一。文章信息密度不低但结构松散，前半部分是 KCM 的三项能力（ServiceTemplateChains、Global Values、IPAM），后半部分是 kOF 的五项更新与 OpenCost 集成，最后是升级须知与已知问题。读它最值得关注的两点：ServiceTemplateChains 解决的是多集群环境下「服务怎么安全升级」这个长期靠人肉流程兜住的问题；而日志后端从 `victoria-logs-single` 切到集群版，则意味着 k0rdent 承认单机日志在真实规模下撑不住。

---

社区才刚上手 k0rdent v0.3.0，我们就给他们准备了一个惊喜：一次非常快、也非常特别的发布。

我们很高兴宣布 [**k0rdent v1.0.0**](https://docs.k0rdent.io/v1.0.0/)。这是一个里程碑版本，把我们对多云环境统一可观测性与成本优化的设想固定了下来。在 **k0rdent Cluster Manager (KCM)** 驱动、**k0rdent Observability & FinOps (kOF)** 能力增强的支撑下，这个版本带来了生产级稳定性、多项新特性以及显著的运维改进，帮助平台工程团队在大规模场景下降低复杂度、获得可见性并控制基础设施成本。

回顾一下，[k0rdent](https://k0rdent.io/) 是一个 Kubernetes 原生的分布式容器管理环境（DCME），帮助平台工程师大规模管理基础设施。它充当「超级控制平面」，对本地、云上与混合环境中的集群和服务提供集中式、模板驱动的生命周期管理。它构建在开放标准之上，简化了面向现代工作负载的、安全且一致的内部开发者平台（IDP）的创建。

下图示意 k0rdent 的分层结构与组件分工：

{{< figure src="/images/posts/cncf/1263-announcing-k0rdent-v1-0-0-manage-distributed-infrastructure-at-massive-scale-leveraging-kubernetes/01-architecture.svg"
    caption="k0rdent 作为超级控制平面：KCM 通过 Cluster API 管集群生命周期，KSM 用 ServiceTemplate 在受管集群上装服务，kOF 收集指标、日志与成本数据落到 VictoriaMetrics / VictoriaLogs，再由 Grafana 展示、OpenCost 做成本分摊。" >}}

### 你已经熟悉的核心组件

- **KCM（Cluster Manager）**：通过 Cluster API 管理 Kubernetes 集群的生命周期、升级与扩缩容
- **KSM（State Management）**：用模板化的声明式 ServiceTemplate 部署并管理服务（例如 Istio、Flux、cert-manager）
- **kOF（Observability & FinOps）**：通过与 VictoriaMetrics、OpenCost 集成，提供指标、日志、仪表盘与成本可见性

**文档：**[QuickStart 指南](https://docs.k0rdent.io/next/quickstarts) **源码：**[GitHub](https://github.com/k0rdent)

### v1.0.0 的关键亮点

1.0.0 版本的关键亮点包括：

- 所有组件的 v1beta1 API 稳定
- 生产级的多集群支持
- 企业级的服务模板化与编排
- 集成 GPU 与 Kubernetes 控制面指标的可观测性

这个版本的设计思路是聚焦新能力：

### k0rdent cluster manager（KCM）的增强

- **ServiceTemplateChains**：支持带条件、有序的服务部署，并可定义升级路径（[#1433](https://github.com/k0rdent/kcm/pull/1433)）

此前 **ServiceTemplateChains** 的设计在「为受管集群上的服务提供有效升级路径管理」这一点上做得不够。主要限制包括：当多条 chain 引用同一个模板时，chain 的选择语义模糊；无法看出升级是否可用；没有区分顺序升级与直接升级。此外，缺少版本化、核心资源之间关系不明，使得升级校验和系统可预测性都受影响。补齐这些缺口，是交付安全、透明、可管理的规模化服务升级的前提。

为了提升服务升级的清晰度与可控性，我们引入了结构化的资源层级——**CD / MCS → ServiceTemplateChain → ServiceTemplate**，并配合 **ServiceTemplate 的版本化**来定义显式升级路径。同时，**环境相关的升级策略**现在可以用不同的 ServiceTemplateChain 来建模，从而在异构基础设施环境中实现更安全、更可预测的发布。

> 💡 **译注**：这里的 **CD / MCS** 指 `ClusterDeployment` 与 `MultiClusterService`，是 k0rdent 的两个核心 CR。之所以要引入三层结构，是因为原先「ClusterDeployment 直接引用 ServiceTemplate」是二维关系：改了模板就是全量变更，没法表达「先升 A 集群、观察两天、再升 B」。加上中间层的 ServiceTemplateChain 之后，升级路径本身成了可声明、可校验的对象，选链歧义和「看不出有没有升级可用」这两个问题才有地方解。

- **Global Values**：可以在多个模板之间共享可复用变量，以支撑一致的多集群配置（[#1535](https://github.com/k0rdent/kcm/pull/1535)）

我们分别在带与不带 global values 的情况下测试了安装与 AWS 集群创建。所有模板都通过 `helm template` 渲染，并检查了渲染结果是否正确。如果未设置 global values，模板行为与这些改动之前完全一致。

对于这样做没有意义的模板我们没有改动：托管 Kubernetes 集群（例如 EKS）或 adopted 集群。

- **IPAM Controller 集成**：在异构环境中自动完成 IP 地址管理（[#1260](https://github.com/k0rdent/kcm/pull/1260)）

目标是交付一套方案，使用 Cluster API 的 In-Cluster IPAM Provider 自动完成 IP 地址分配与 DNS 记录更新。这个方案旨在减少人工干预、保证网络一致性并提升整体运维效率。受益方包括平台负责人、网络运维经理与安全团队——他们能减少手工任务、提升网络记录的准确性、获得更高的运维效率。

主要交付内容包括：

1. **自动 IP 分配**：依据经过批准的业务规则与策略分配 IP 地址，减少人工操作。
2. **自动 DNS 更新**：确保在 IP 分配完成后，DNS 记录被准确、及时地更新。
3. **可复用的 ServiceTemplate**：一个清晰、声明式的模板，把 IP 管理的业务逻辑封装起来。

*假设：*

- 底层基础设施支持所提出的自动化方式。
- 现有用于 IP 分配的业务策略足够清晰，可以被有效转化为方案。

*限制：*

- 初始版本只聚焦一种自动化的 IPAM 方案。
- 定制能力限于预定义的业务规则与策略。
- 更高级的网络或 DNS 配置不在这一阶段范围内。

### k0rdent Observability & FinOps（kOF）

当组织把 Kubernetes 运维扩展到云上与本地环境时，**可观测性与财务可问责性**就变得关键。[**k0rdent Observability & FinOps（kOF）**](https://github.com/k0rdent/kof) 模块正是为此而生：它把稳健的指标、日志与成本可见性集成进 k0rdent 平台。

kOF 仓库交付了一套完整、可组合的可观测性栈，对**多集群监控**、**GPU 利用率跟踪**、**控制面健康可见性**以及基于开放标准的 **Kubernetes 原生 FinOps 报表**提供一等支持。

它构建在以下业界领先工具之上：

- **VictoriaMetrics**：可扩展的长期时序指标与日志
- **Grafana**：可定制、预配置好的仪表盘
- **OpenCost**：Kubernetes 成本监控与 FinOps 对齐
- **OpenTelemetry**：控制面组件的结构化可观测性

#### 1. NVIDIA GPU 监控

开箱即用的 Grafana 仪表盘为运行在 NVIDIA 节点上的工作负载提供实时 GPU 利用率指标。这对必须仔细跟踪并优化 GPU 资源的 AI/ML 环境尤其有用。

该仪表盘基于官方 [NVIDIA dcgm-exporter](https://github.com/NVIDIA/dcgm-exporter/blob/main/grafana/dcgm-exporter-dashboard.json)，另外从仓库中已有仪表盘继承了几个模板 key。

仪表盘假定 DCGM Exporter 的指标正在被采集。这要求存在一个指向 DCGM Exporter 指标端点的 ServiceMonitor 资源。

注意：NVIDIA GPU Operator 会部署 DCGM Exporter，但默认**不会**为它创建 ServiceMonitor 资源。

特性参考：[[#257](https://github.com/k0rdent/kof/pull/257)]

#### 2. 重构 API metrics

在这个 kOF 新版本中，Kubernetes API 指标采集被重构，Prometheus receiver 的配置错误也被修复。这是向 [opentelemetry-kube-stack](https://github.com/open-telemetry/opentelemetry-helm-charts/tree/main/charts/opentelemetry-kube-stack) Helm chart 的 collectors 统一迈出的一小步。

具体改动包括：

- 把 kubernetes-api 指标采集迁移到 ServiceMonitor
- 从 cluster collector 中移除 prometheus receiver

特性参考：[[#259](https://github.com/k0rdent/kof/pull/259)]

> 💡 **译注**：这里的方向值得留意——把「采集配置」从 Collector 内部的 receiver 挪回到 ServiceMonitor，本质上是把采集目标交还给 Kubernetes 原生的声明式机制（ServiceMonitor / PodMonitor），让 Collector 只负责接收与转发。这样做的收益是配置只有一份、可以通过 CR 复用、也能直接与 `opentelemetry-kube-stack` 这类上游 chart 对齐；代价是失去 receiver 层面更细的过滤能力。

#### 3. 进阶日志能力

社区的反馈是：日志存储必须高可用、可扩展。

当时使用的 VLS 是个不错的工具，但它（还）没有集群版本。因此我建议提供一层配置能力，让我们可以部署 OpenSearch/Loki 之类的其他方案。

配合一个中间的日志缓冲区（[#177](https://github.com/k0rdent/kof/issues/177)），我们可以在其上运行 Kafka connectors / Logstash 之类的「扇出」机制，从而能轻松加入用户需要的任何特定存储。

更新：请使用 <https://docs.victoriametrics.com/victorialogs/cluster/>

随着对 **VictoriaLogs 集群模式**的支持，kOF 提升了日志管理的性能、保留能力与查询可扩展性。从 `victoria-logs-single` 迁移到 `victoria-logs-cluster`，带来了多租户日志存储与长期归档能力。

特性参考：[[#274](https://github.com/k0rdent/kof/pull/274)]

#### 4. 通过 annotation 做按集群配置

kOF 用户当时在搭实验环境（用户很多），安装自签证书是快速搭建实验环境的常规步骤，社区迟早也要做这件事。

所以我们需要能为 `promxyservergroup` 与 `grafanadatasource` 对象配置 `tls_skip_verify`。

我们原本在[这里](https://github.com/k0rdent/kof/blob/v0.3.0/kof-operator/internal/controller/clusterdeployment_kof_cluster_role.go#L532)传 `HTTPClientConfig`，其中包含[这里](https://github.com/k0rdent/kof/blob/v0.3.0/kof-operator/api/v1alpha1/promxyservergroup_types.go#L43-L56)的 `TLSConfig.InsecureSkipVerify`，但确实没有办法通过 values 优雅地传入，`GrafanaDataSource` 也是一样。

新的 [PR #276](https://github.com/k0rdent/kof/pull/276) 允许使用 Kubernetes annotation 为 Promxy 与 Grafana 数据源按集群定制 HTTP client 参数。这有助于精细调整跨集群通信与安全设置。

#### 5. 资源配置与成本控制

管理员可以**自定义可观测性栈各组件的 CPU 与内存限额**，以在异构环境中保证性能一致，并优化基础设施成本。

特性参考：[#263](https://github.com/k0rdent/kof/pull/263)

### FinOps 集成：OpenCost

kOF 模块集成了 CNCF 沙箱项目 **OpenCost**，把透明的成本可见性直接带进 Kubernetes 原生工作流。这让平台团队与财务相关方能：

- 按 namespace、工作负载或标签分析成本
- 把资源用量与实际支出关联起来
- 用准确的数据驱动成本优化决策

原文此处附有一张 kOF 示意图，说明区域集群里发生了什么（该图未随抓取版本保留）。

### GitOps 就绪与企业兼容

kOF 的 Helm charts 与 manifests 完全兼容 GitOps 工作流，包括 ArgoCD 与 FluxCD。配置是声明式的，并支持跨环境的安全交付流水线。

**v1.0.0 的稳定性与可靠性改进：**

- 修复了 IPAM 与 OpenStack provider 中的 CR 引用问题（[#1522](https://github.com/k0rdent/kcm/issues/1522)、[#1496](https://github.com/k0rdent/kcm/issues/1496)）

k0rdent 需要实现 IPAM controller，让它 reconcile `ClusterIpamClaims` 并产出 `ClusterIpams`，后者会引用 `IPAddressClaims`。
如 issue [#1198](https://github.com/k0rdent/kcm/issues/1198) 所述。

- 增强了端到端测试的可靠性与配置处理（[#1517](https://github.com/k0rdent/kcm/issues/1517)、[#1463](https://github.com/k0rdent/kcm/issues/1463)）
- 改进了 VictoriaMetrics 服务的 Helm chart 资源调优（[#279](https://github.com/k0rdent/kof/pull/279)）
- 修复了 Istio 的 Helm 仓库兼容性与远端 secret 问题（[#282](https://github.com/k0rdent/kof/pull/282)、[#270](https://github.com/k0rdent/kof/pull/270)）

## 升级说明

- v1alpha1 API 在这个版本中仍然可用，但已被正式弃用。用户应迁移到 `ClusterTemplate`、`ServiceTemplate` 与 `ProviderTemplate` 资源的 v1beta1 版本。
- 所有自定义工具都应更新以适配 v1beta1，因为未来版本会移除对 v1alpha1 的支持。
- 建议在升级前用 Velero 备份管理集群。
- 详细的升级指南见[升级文档](https://docs.k0rdent.io/1.0.0/admin/upgrade/)。

## 弃用与已知问题

### 已弃用

- 所有 v1alpha1 API
- 传统日志后端 `victoria-logs-single`（请迁移到 `victoria-logs-cluster`）

### 已知问题

- 集群部署完成后，Grafana 仪表盘可能需要最多 60 秒才初始化完成
- MultiClusterService 定义中的优先级冲突可能需要人工解决
- 在高延迟网络环境中，IPAM 的 reconcile 可能被延迟
- 跨云厂商的 Velero 恢复可能需要排除某些资源（参见文档中的指引）

## 发布元数据

| **Key** | **Value** |
| --- | --- |
| Helm Charts | kcm: 1.0.0, kof: 1.0.0, ksm: 1.0.0 |
| OCI Registry | ghcr.io/k0rdent |
| SBOM | 开源版不包含 |
| OCI Signature Support | 仅企业版 |
| Release Tags | 所有组件统一 v1.0.0 |

## 🙌 贡献者

非常感谢以下贡献者让这次发布成为可能：
[@gmlexx](https://github.com/gmlexx)、[@denis-ryzhkov](https://github.com/denis-ryzhkov)、
[@ramessesii2](https://github.com/ramessesii2)、[@aglarendil](https://github.com/aglarendil)、
[@kylewuolle](https://github.com/kylewuolle)、[@a13x5](https://github.com/a13x5)、
[@eromanova](https://github.com/eromanova)、[@zerospiel](https://github.com/zerospiel)、
[@BROngineer](https://github.com/BROngineer)、[@cdunkelb](https://github.com/cdunkelb)

## 组件与 Provider 版本

| **组件 / Provider** | **版本** |
| --- | --- |
| Cluster API | v1.9.7 |
| CAPI Provider AWS | v2.8.2 |
| CAPI Provider Azure | v1.19.4 |
| CAPI Provider Docker | v1.9.6 |
| CAPI Provider GCP | v1.8.1 |
| CAPI Provider Infoblox | v0.1.0-alpha.8 |
| CAPI Provider IPAM | v0.18.0 |
| CAPI Provider k0smotron | v1.5.2 |
| CAPI Provider OpenStack (ORC) | v0.12.3 / v2.1.0 |
| CAPI Provider vSphere | v1.13.0 |
| Project Sveltos | v0.54.0 |

### 了解更多

- [kcm v1.0.0 发布说明](https://github.com/k0rdent/kcm/releases/tag/v1.0.0)
- [kof v1.0.0 发布说明](https://github.com/k0rdent/kof/releases/tag/v1.0.0)
- [v1.0.0 文档](https://docs.k0rdent.io/v1.0.0/quickstarts/)

**加入 k0rdent 社区**

今天的平台工程师面临越来越高的要求，但他们不必独自应对。k0rdent 是 100% 开源、社区驱动的项目，提供高效管理分布式基础设施所需的灵活性、工具与生态。

k0rdent 由一支充满热情的国际开发者团队构建，依靠协作成长。我们欢迎贡献与想法，共同扩展并改进这个项目。

*参与方式：*

⭐️ 给 [**k0rdent**](https://github.com/k0rdent/k0rdent) 项目点个 star
✅ 浏览 [**GitHub 上的 k0rdent 社区仓库**](https://github.com/k0rdent/community)
✅ 加入 [**CNCF Community Slack**](http://slack.cncf.io/) 的 #k0rdent 频道（先注册 CNCF Slack，再加入 #k0rdent）
✅ 填写[**社区邀请表**](https://forms.gle/EDwvAH11fsKmrar78)，参加 k0rdent 团队定期的 Office Hours

**成为这场运动的一部分——让我们一起构建 Kubernetes 原生基础设施的未来！**

**快速上手**

你现在就可以按照 [QuickStart 指南](https://docs.k0rdent.io/v1.0.0/quickstarts/)与部署说明试用 [k0rdent v1.0.0](https://docs.k0rdent.io/v1.0.0/)。反馈、问题或支持需求，请通过邮件、Slack 或 GitHub Issues 联系我们。我们很期待听到你的体验。

---

## 总结

1. **v1.0.0 的实质是「API 冻结 + 升级路径建模」**：v1beta1 稳定、v1alpha1 弃用，意味着自定义工具必须跟着迁移；ServiceTemplateChains 则把过去靠人肉流程兜住的跨集群升级，变成了可声明的对象。
2. **kOF 从附加模块变成了发布主角**：GPU 监控、API metrics 重构、日志后端集群化、按集群定制 HTTP client、资源限额，五项都指向同一个目标——让可观测性栈能在异构环境里统一部署且成本可控。
3. **日志后端换代的信号很明确**：从 `victoria-logs-single` 到 `victoria-logs-cluster`，等于承认单机日志在真实规模下撑不住，多租户与长期归档成为必需项。
4. **升级前必做两件事**：用 Velero 备份管理集群，把自定义工具与 CR 迁到 v1beta1。这两步顺序不能颠倒。
5. **已知问题都在运维路径上**：Grafana 初始化延迟、MultiClusterService 优先级冲突、高延迟下的 IPAM reconcile、跨云 Velero 恢复需排除资源——它们不影响功能，但会影响你的首个部署体验，值得在变更窗口里预留时间。
6. **一句话概括**：k0rdent v1.0.0 把「多集群 + 服务模板 + 可观测性/成本」三件事收进一个超级控制平面，并第一次为服务升级提供了可校验的模型。
