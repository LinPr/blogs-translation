# Karmada 在 AIML INSTITUTE 的落地实践

> 原文标题：Karmada in AIML INSTITUTE
> 原文链接：https://www.cncf.io/blog/2022/09/06/karmada-in-aiml-institute/
> 发布日期：2022-09-06

---

## 核心要点

- AIML INSTITUTE 有 50+ 个自建集群，单个集群节点数从数百到数千，且资源异构（含 GPU 集群、K3s 边缘集群），统一管理成了刚需。
- 选型硬指标有四条：集群 API 要足够抽象、兼容 Kubernetes 原生 API 与 CRD、支持多集群调度策略与按需伸缩、控制面要能随规模水平扩展。
- 选定 Karmada 的决定性原因是三点：独立 etcd、独立 scheduler、agent/非 agent 两种接入方式。
- 基于 Karmada 的 Cluster CRD，他们把集群创建、校验、注册、跨部门协作这一整套流程自动化，管理员不再手工加集群。
- 资源分发依赖「机制与策略分离」：PropagationPolicy 定义分发范围、OverridePolicy 定义各集群差异化配置，终端用户只提交原生 API。
- 从 v0.5 跟到 v1.0，团队有两人成为 Karmada member，并把问题与新想法持续反馈回社区。

## 导读

这是一篇用户侧的多集群选型与落地记录，作者是 Hurricane Engines 容器平台技术负责人、Karmada member 徐源昌。文章先交代 AIML INSTITUTE 的集群规模与异构现状，再逐条列出选型原则，然后解释为什么这些原则最终指向 Karmada，最后用五个具体场景说明 Karmada 是怎么被嵌进现有平台的：集群管理自动化、多集群调度、差异化配置、状态聚合，以及与 Velero、GPU 调度器的集成。读完之后你能拿到一份「多集群方案该按什么维度打分」的清单，以及把 Karmada 落到平台产品里的具体做法。

---

## 背景

AIML INSTITUTE 是一家帮助企业在数字化转型中构建一体化云原生解决方案的技术公司。其主打产品是 MSP Cloud Native Application Platform，聚焦云原生、数据智能，以及应用的安全、性能与智能化。该平台提供定制化的云原生、大数据、AI 与信息安全服务，覆盖从开发、运行到运维的整个生命周期。

他们的平台构建在 Kubernetes 之上，因此不绑定云厂商。客户可以在不考虑厂商差异的前提下托管服务应用。客户对多云的要求越来越高，集群的规模与数量、以及运维复杂度都在急剧上升，他们必须找到一条能满足客户需求的路。在调研、比较并测试了多个开源项目与自研方案之后，AIML INSTITUTE 最终选择了 CNCF Sandbox 项目 Karmada。下面说明选择 Karmada 的理由以及它的实施方式。

## 多集群方案选型

目前 AIML INSTITUTE 有约 50+ 个自建集群，每个集群有数百到数千个节点。这些集群是异构的：有些集群包含 GPU 这类异构计算资源，有些边缘集群是用 K3s 搭建的。因此，AIML INSTITUTE 基于以下原则来选择多集群方案。

- 集群的 API 定义必须足够抽象、足够灵活，能描述集群状态、资源与成员。对于集群内的异构成员与异构集群，只需要一层很薄的胶水。
- 方案必须兼容 Kubernetes 原生 API 与 CRD。这样现有系统可以零改造或极小改造地迁移到多集群环境。
- 方案必须支持多集群资源调度策略与可定制的伸缩能力，因为散落在世界各地的集群需要在一个统一平台上管理。
- 控制面必须具备高可用与高性能，使多集群系统能够随规模增长而水平扩展。

为什么是 Karmada？首先，Karmada 兼容 Kubernetes 原生 API 与 CRD。其次，Karmada 的架构与 Kubernetes 相似，二者都是渐进式、可扩展的。更重要的是，相比其他 Kubernetes 项目，Karmada 有几点独特优势：

- **独立的 etcd 集群**：Karmada 让控制面能够为更多资源提供存储，而不影响 Kubernetes 集群；并且允许在控制面上进一步拆分大体量资源对象，以支撑更大规模的管理。
- **独立的 scheduler**：Karmada 用独立的调度器实现多集群调度。
- **Agent / 非 Agent 接入**：与控制面上一体化的系统相比，agent / 非 agent 两种接入方式能适配更多场景。

下图概括了资源从用户到成员集群、再回流到统一视图的链路：

{{< figure src="/images/posts/cncf/249-karmada-in-aiml-institute/01-propagation.svg"
    caption="Karmada 的资源分发链路：用户提交原生 Kubernetes 资源，控制面按策略分发到成员集群，成员集群通过 agent 或直连同步状态，最终在控制面聚合成统一视图。" >}}

## Karmada 的实施

### 多集群管理

当集群在规模以及版本、配置、计算资源、API 资源上的差异同时增长时，管理复杂度会显著上升。自动化系统是解法。基于 Karmada 定义的 Cluster CRD，AIML INSTITUTE 把多集群管理自动化，从而卸掉系统管理员的负担。

#### **精简集群管理**

Karmada 为控制面与成员集群之间的协作提供了两种集群同步模式。

1. **Push 模式**：Karmada 控制面直接管理成员集群并同步资源。用户只需把成员集群注册到 Karmada 控制面，不需要部署额外组件。
2. **Pull 模式**：成员集群主动从 Karmada 控制面拉取资源并同步自身状态。用户只需在成员集群中部署 `karmada-agent` 组件，该组件会自动注册集群。

两种模式的选择可按网络位置来定：

| **Karmada 控制面** | **成员集群** | **同步模式** |
| --- | --- | --- |
| 公有云 | 私有云 | Pull |
| 公有云 | 公有云（公网） | Pull |
| 公有云 | 公有云（私网） | Push |

> 💡 **译注**：为什么「公网走 Pull、私网走 Push」这条经验值得记住？Push 模式要求控制面能直连成员集群的 apiserver，跨公网时这等于把控制面的凭据和入口暴露在公网上；Pull 模式反过来，由成员集群里的 `karmada-agent` 主动去连控制面，只需放行出方向流量，边界收敛在成员侧。而当两边同在私网时，Push 省掉了每个集群一个常驻 agent 的资源开销，链路也更短。

#### **自动化集群管理**

新增一个 Kubernetes 集群是复杂的事，涉及集群创建、校验与注册，以及跨部门协作。AIML INSTITUTE 在其上叠加了与服务相关的管理策略。这里的混合云系统同时管理云上与本地 IaaS 资源。

### 把 Karmada 集成进现有平台

AIML INSTITUTE 把上述能力与自己的云平台集成，以简化系统运维与管理员操作。

## 多集群资源管理与调度

如果一个多集群项目用 CRD 去封装 Kubernetes 原生 API，它们将很难与现有系统互联，需要很重的改造成本。更糟的是，这会把资源管理与调度的复杂度暴露给用户和系统运维人员。Karmada 在这方面出人意料地好用。作为一个与 Kubernetes 原生 API 完全兼容的多集群容器编排项目，Karmada 允许用户在不做任何修改的情况下把现有集群资源分发到多个集群，并接管多集群资源管理与调度的复杂度。

这套工作流实现了「机制与策略分离」的设计。Karmada 定义了一套多集群资源管理机制以及相关策略：它为系统管理员提供分发策略（propagation policy）来定义资源跨集群的分发范围，提供覆盖策略（override policy）来定义多个集群之间的差异化配置。终端用户只需要提交自己的 Kubernetes 原生 API 声明。

### 高级调度策略

与其他多集群系统不同，Karmada 支持多种高级调度策略：

- **定向调度（Directional）**：类似 Kubernetes 中把 Pod 调度到节点，该模式把待部署的资源调度到指定集群。
- **亲和性（Affinity）**：与 Kubernetes 中类似，该模式支持 label selector、match expression 等语法。
- **污点与容忍（Taints and tolerations）**：与 Kubernetes 中类似。Karmada 的集群 API 声明集群的污点；如果某个资源能容忍某个集群的污点，它就能被调度到该集群。

此外，Karmada 实现了一套与 Kubernetes 类似的调度器框架。当默认调度策略满足不了需求时，AIML INSTITUTE 会自定义调度策略作为补充。Karmada 还在分发策略中提供了 **SchedulerName** 字段，用来决定使用哪个调度器；该字段可以替换默认调度器，以满足复杂场景下更高的调度要求。总结来说，Karmada 支持灵活的调度策略、按需伸缩与多调度器架构。这些能力满足了 AIML INSTITUTE 的需求，并以两种方式开放给用户：

1. **模板（Templates）**：用户填写 Kubernetes 原生 API 声明后，可以选择系统创建的模板来声明这些调度策略。得益于 Karmada，系统同时支持模板的增删改查。
2. **策略（Strategies）**：把能力可视化，供用户选择。

### 多集群的差异化资源配置

多个集群的工作负载配置（例如容器镜像 tag）往往不同。AIML INSTITUTE 把 Karmada 的覆盖策略封装起来提供给用户。

### 多集群资源状态聚合

资源运行在多个集群中，把它们的状态聚合起来形成统一视图至关重要。Karmada 会聚合原生 Kubernetes 资源的状态，平台正是基于这些状态构建的。

## Karmada 与现有系统的集成

把 Karmada 与 AIML INSTITUTE 的现有系统集成是容易的。AriesSurface 是 AIML INSTITUTE 尝试从单集群迁移到多集群的第一个项目。AriesSurface 是一个基于流水线（DAG）的巡检系统，用来检测部署链路与集群数据一致性，这两个都是集群的关键指标。借助 Karmada，AriesSurface 被重构为多集群巡检系统，可以全局观测各集群状态。其新架构的工作方式如下：

1. 巡检系统通过 Karmada 的资源分发把 CRD 下发到成员集群。
2. 成员集群的 surface controller 监听 CRD 的创建事件，根据定义渲染出流水线并计算 DAG。控制器执行 DAG 并生成巡检结果。
3. 控制面运行一个 detector，收集、聚合并计算巡检结果。成员集群链路状态变得可感知，从而带来更有效的跨集群部署与调度。
4. 巡检系统还会绘制被检链路在不同时间点上的时序状态，用于追溯异常。

## Karmada 与社区生态的集成

Karmada 的设计使它易于与其他社区项目集成。把 Karmada 与 Velero 集成即可实现多集群备份与恢复：Velero 的多集群备份与恢复 CRD 被加到 Karmada 控制面，并按 Karmada 的分发策略分发到指定成员集群；Backup 与 Restore 控制器负责调和状态，并聚合成员集群中 Velero 的 CRD 状态。

## Karmada 管理多集群异构资源

AIML INSTITUTE 基于 Karmada 快速搭建了一个多集群 GPU 资源管理的原型系统。底层用分时共享模型把 GPU 算力虚拟化：同一节点上的多个 Pod 可以共享一张或多张 GPU 卡。每个节点的 GPU agent 实现 GPU device plugin，把虚拟化的 GPU 核与 GPU 显存注册为扩展资源。GPU Scheduler 是 Karmada 中的一个 Kubernetes 调度器插件，负责调度这些扩展资源。多集群 GPU 管理的基本思路是统一 GPU 资源视图与调度：用户提交 GPU 相关工作负载与分发策略，GPU Scheduler 据此做一次简单调度；GPU Scheduler 还会收集各成员集群的 GPU 资源信息，以执行两层调度。

## 总结

Karmada 为 AIML INSTITUTE 的多集群管理带来了以下收益：

1. 得益于 Karmada 对 Kubernetes 原生 API 的兼容性，现有的资源定义可以在不做修改的情况下迁移到多集群环境。
2. 基于 Karmada 的集群 API、Cluster Controller 以及 pull/push 模式，建立了一套多集群控制标准，使任何上层系统的多集群管理能力都能统一输出。
3. 基于 Karmada 内置的控制器、调度器插件以及与 Kubernetes 等价的扩展调度器，实现了面向具体场景的多集群资源调度与编排。
4. Karmada 灵活的架构设计使现有单集群系统能够快速切换为多集群系统。

AIML INSTITUTE 见证了 Karmada 的成长。从 Karmada v0.5 到 v1.0，AIML INSTITUTE 几乎参加了每一次周会，也见证了许多令人兴奋的特性从提案走向合并。团队中有两人成为 Karmada member。这是开源项目与商业公司之间的良性循环：Karmada 帮助 AIML INSTITUTE 构建系统，AIML INSTITUTE 把问题与新想法反馈给社区。在这个过程中，团队在为社区做贡献的同时也加深了对开源的理解。欢迎更多开发者参与社区。

---

## 总结

- **选型的重点不是功能清单，而是「不改造」**：AIML INSTITUTE 把「兼容原生 API 与 CRD」放在很前面，因为 50+ 个已有集群的迁移成本远高于方案本身的差异。凡是要求用新 CRD 重新封装一遍资源的方案，都被这条原则筛掉了。
- **独立 etcd 是规模化的前提**：多集群控制面承载的资源对象数量与单集群不是一个量级，把控制面存储与业务集群解耦，才能在不影响业务集群的前提下扩容。
- **Push / Pull 不是二选一，而是按网络边界分工**：公网跨云走 Pull（出方向连接、边界在成员侧），私网内走 Push（少一个常驻 agent、链路更短）。
- **机制与策略分离是 Karmada 最值得学的设计**：资源如何分发（机制）与分发到哪、怎么差异化（策略）分开，终端用户面对的仍然是一份原生 YAML，复杂度被收在平台侧。
- **落地路径可以先从「一个系统」开始**：AriesSurface 这个巡检系统是最先迁移的，验证完链路再推广，比一次性改造全部业务风险低得多。
- 一句话概括：多集群方案的成败取决于它能否让已有单集群资产「零改造」地扩散到多集群。
