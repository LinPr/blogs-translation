# 云原生混沌工程：提升 Kubernetes 应用韧性

> 原文标题：Cloud native chaos engineering – Enhancing Kubernetes application resiliency
> 原文链接：https://www.cncf.io/blog/2019/11/06/cloud-native-chaos-engineering-enhancing-kubernetes-application-resiliency/
> 发布日期：2019-11-06
> 原文作者：Uma Mukkara（MayaData COO）

---

## 核心要点

- 混沌工程的定义是把故障提前注入系统，让那些「迟早会发生」的云、可用区、网络、bug 问题在上线影响用户之前暴露并修复。
- 作者给出「云原生混沌工程」的四条判据：完全开源（Apache 2.0）、用 Kubernetes CRD 作为混沌管理 API、可扩展可插拔的执行器、有广泛社区共享实验的 hub——四条必须同时满足。
- Litmus 自称是当时唯一同时满足这四条的框架，由 Chaos CRD/API、Chaos Operator、混沌库与插件框架、Chaos Hub 四部分组成。
- 三个 CRD 分工明确：ChaosEngine 绑定「应用 ↔ 实验」，ChaosExperiment 声明实验类型与参数，ChaosResult 由 Operator 在实验后写入、每个 ChaosEngine 一份。
- 最重要的实践主张是把混沌测试左移到开发阶段与 CI 管道，当作单元测试、集成测试、BDD 之后的第四类测试来写。

## 导读

这篇文章要回答的是：混沌工程为什么需要一个新的限定词「云原生」，以及落到 Kubernetes 上具体长什么样。作者先用四条硬判据把「云原生混沌工程」定义成一个可以逐条核对的标准，再用 Litmus 的四个组件说明这些判据怎么实现，最后给出使用场景的排序——开发阶段、CI 管道、生产环境。读完你能判断一个混沌工具是不是真的「Kubernetes 原生」，也能照着 ChaosEngine/Experiment/Result 这三个对象设计自己的实验与结果留存方式。

---

## 把云原生原则延伸到混沌工程

无论你在把软件推上生产之前多么努力地测试找问题，故障依然会发生——云和可用区会出问题，网络会断，还有，是的，bug 总会让人感觉到它的存在。韧性（resilience）衡量的是系统承受这类故障的能力——一个高韧性的系统，例如由松耦合、可独立重启和扩缩的微服务构建的系统，能在不影响用户的情况下克服这些故障。混沌工程是在故障自然发生之前主动把它们注入系统的实践。如今混沌工程已被公认为必要手段，用来确保当今频繁变更、高度复杂的系统能够达到所需的韧性。通过混沌工程，未预料到的失败场景可以在引发用户问题之前被发现并纠正。

大规模采用已经让 Kubernetes 成为软件开发与运维最重要的平台之一。「云原生」是一个被过度使用的词，被许多传统厂商拿去指代几乎任何东西；甚至 CNCF 也允许用云原生这个词去描述一些比云原生模式早了几十年的技术。就本文而言，我想采用一个更技术化的云原生定义：云原生是这样一种架构，其中组件是松耦合的微服务，更具体地说，这些微服务部署在由 Kubernetes 及相关项目编排的容器中。

在本文中，我想介绍一个相对较新、或较少被使用的说法——「云原生混沌工程」，其定义为：聚焦于（并构建于）Kubernetes 环境、应用、微服务和基础设施之上的工程实践。

CNCF 首先且最重要的身份是一个开源社区（有些项目可能不严格属于云原生，但它们都是开源的）。如果 Kubernetes 不是开源的，它不会成为软件开发与运维的事实标准平台。基于这一点，我想提出这样的主张：云原生混沌工程必然建立在开源技术之上。

> 💡 **译注**：为什么作者要花一整段去重新定义「云原生」？因为这个词一旦被放宽，混沌工具就可能只是「能在 Kubernetes 上跑的脚本集合」。他强调的是「构建在 Kubernetes 的扩展机制（CRD/Operator）之上」——工具本身必须是被 Kubernetes 调度和管理的对象，而不是外挂的黑盒。

## 云原生混沌工程框架的 4 条原则

1. **开源**——框架必须在 Apache2 许可证下完全开源，以鼓励更广泛的社区参与和审查。迁移到 Kubernetes 平台的应用数量是无限的。在如此大的规模下，只有开放混沌（Open Chaos）模式才能繁荣并获得所需的采用。
2. **用 CRD 管理混沌**——Kubernetes 原生，这里指用 Kubernetes CRD 作为 API，让开发者和 SRE 都能构建和编排混沌测试。CRD 充当供应和管理混沌的标准 API。
3. **可扩展、可插拔**——云原生方案为何能胜出的一个经验是：它们的组件可以相对容易地被替换，并按需引入新的组件。其他开源开发者开发的任何标准混沌库或功能，都应该能被集成进这个可插拔框架并由它编排测试。
4. **广泛的社区采用**——一旦有了 API、Operator 和插件框架，我们就具备了「以通用方式注入混沌」所需的全部要素。混沌将针对众所周知的基础设施（如 Kubernetes）或应用（如数据库）或其他基础设施组件（如存储、网络）运行。这些混沌实验可以复用，而广泛的社区有助于发现并贡献其他高价值场景。因此，混沌工程框架应提供一个中心化的 hub 或 forge，用于共享开源混沌实验，并支持通过代码协作。

## Litmus 简介

Litmus 是一个面向 Kubernetes 的云原生混沌工程框架。它的独特之处在于同时满足上述 4 条。Litmus 最初是作为一套混沌工具集起步的，用来为 CNCF SandBox 项目 OpenEBS 跑 E2E 流水线——例如支撑 OpenEBS.ci——后来演化为一个完全开源的框架，用于在基于 Kubernetes 的系统上构建和运行混沌测试。它由四个主要组件组成：

- Chaos CRD 或 API
- Chaos Operator
- 混沌库与插件框架
- Chaos Hub

## Chaos API

目前 Litmus 提供三个 API：

- ChaosEngine
- ChaosExperiment
- ChaosResult

**ChaosEngine：**

ChaosEngine CR 针对给定应用创建，并打上 appLabel 标签。这个 CR 把一个或多个 ChaosExperiment 绑定到一个应用上。

**ChaosExperiment：** ChaosExperiment CR 用来持有并操作针对某个应用的实际混沌细节。它定义实验类型和实验的关键参数。

**ChaosResult：** ChaosResult CR 由 Operator 在实验运行后创建。每个 ChaosEngine 维护一份 ChaosResult CR。ChaosResult CR 有助于理解某个 ChaosExperiment 的结果。这个 CR 用于生成混沌分析，这可能非常有用——例如当某些组件在多次混沌实验之间被升级后，结果需要被方便地对比。

下图示意一次混沌实验从声明到结果的流转：

{{< figure src="/images/posts/cncf/051-cloud-native-chaos-engineering-enhancing-kubernetes-application-resiliency/01-flow.svg" caption="ChaosEngine 把应用与 ChaosExperiment 绑在一起，Operator 监听这些 CR 并调用具体 Executor 注入故障，最后把判定写回 ChaosResult。开发者只需要声明「想测什么」，不必关心故障怎么注入。" >}}

## Chaos Operator

Litmus Operator 用 Operator-SDK 实现。这个 operator 管理混沌 CR 的生命周期。Litmus 自身的生命周期也可以用这个 operator 管理，因为它遵循生命周期管理 API 的要求。混沌 operator 也可以在 [operatorhub.io](https://operatorhub.io/operator/litmuschaos) 上获取。

## 混沌库与外部插件

实际注入混沌由混沌库或混沌执行器完成。例如，Litmus 项目已经构建了一个名为「LitmusLib」的混沌库。LitmusLib 知道如何杀掉一个 pod、如何制造 CPU 打满、如何占用内存、如何杀掉一个节点，以及若干其他故障与降级。与 LitmusLib 类似，还有其他开源混沌项目，比如 Pumba 或 PowerfulSeal。CNCF landscape 中有各类混沌工程项目的更多信息。如下图所示，Litmus 插件框架允许其他混沌项目利用 Litmus 来做混沌编排。例如，你可以用 Pumba 或 PowerfulSeal 为 pod-kill 实验创建一份 chaos chart，并通过 Litmus 框架执行它。

*\* PowerfulSeal 和 Pumba 仅作示例展示。*

> 💡 **译注**：把「注入方式」和「编排方式」解耦，是这个框架最关键的设计。故障注入的代码往往依赖具体的运行时与内核能力（比如用 cgroup 制造 CPU 压力），重写成本高；而实验的编排、结果判定、留档是可复用的。插件框架让社区已有的 Pumba/PowerfulSeal 不必重写，就能被纳入同一套 CRD 驱动的流程。

## Chaos Hub

Chaos chart 位于 [hub.litmuschaos.io](https://hub.litmuschaos.io/)。ChaosHub 把所有可复用的混沌实验汇集在一起。应用开发者和 SRE 分享他们的混沌经验供他人复用。这个 hub 的目标是让开发者把他们用来在 CI 管道中验证应用的失败测试分享给用户，而用户通常是 SRE。

目前 chaos hub 中有 Kubernetes 混沌和 OpenEBS 混沌的 chart。我们期待未来收到更多社区贡献。

## Litmus 的示例用例

Litmus 最简单的用例是应用开发者在开发阶段就使用它。混沌工程过去仅限于生产环境，近来我们看到这种做法开始被 CI 管道采用。而有了 Litmus，在开发期间也可以做混沌测试。就像单元测试、集成测试和行为驱动测试一样，混沌测试是开发者执行负面测试场景、在代码合入仓库之前检验其韧性的一种测试哲学。混沌测试可以非常容易地附加到应用上，如下所示：

其他用例包括在 CI 管道和生产环境中引入混沌。

## 小结

通过引入 chaos operator、chaos CRD 和 chaos hub，Litmus 具备了云原生混沌工程的全部关键要素。

### 重要链接：

GitHub：[github.com/litmuschaos](https://github.com/litmuschaos/litmus)

Twitter：[@litmuschaos](https://twitter.com/litmuschaos)

Chaos Charts：[hub.litmuschaos.io](https://hub.litmuschaos.io/)

社区 Slack：[K8S Slack 上的 #litmus 频道](https://kubernetes.slack.com/messages/CNXNB0ZTN)

## 总结

- 判断一个混沌工具是否「云原生」，用四条判据逐一核对：开源许可、CRD 作为 API、执行器可插拔、有共享实验的 hub；只满足其中一两条的工具本质上仍是外挂脚本。
- ChaosResult 的价值常被低估：它让同一实验在组件升级前后可对比。没有结果留档，混沌测试就只是一次性的破坏性操作，而不是可回归的资产。
- 最容易踩的坑是把混沌测试只放在生产：作者的主张是左移到开发和 CI，用负面测试在合入前拦住韧性缺陷，生产环境的实验只作为最后一道确认。
- 四条原则里「社区采用」是最难的一条——它要求实验能像代码一样被共享和复用，这也是 Chaos Hub 存在的理由，而 hub 的内容厚度决定了框架的实际价值。
