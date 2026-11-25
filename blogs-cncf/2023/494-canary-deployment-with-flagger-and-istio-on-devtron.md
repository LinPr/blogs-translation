# 在 Devtron 上用 Flagger 与 Istio 做金丝雀发布

> 原文标题：Canary deployment with Flagger and Istio on Devtron
> 原文链接：https://www.cncf.io/blog/2023/08/23/canary-deployment-with-flagger-and-istio-on-devtron/
> 发布日期：2023-08-23
> 原文作者：Rupin Solanki

---

## 核心要点

- Flagger 是 Flux 项目下的 Kubernetes Operator，把金丝雀、A/B 测试、蓝绿、流量镜像四种渐进式交付策略做成声明式对象 `Canary`，发布过程由 controller 自动推进。
- 流量切分不是 Flagger 自己实现的：它改写 Istio 的 `VirtualService` 与 `DestinationRule`，底层由 Envoy sidecar 按权重转发，因此业务代码零改动。
- 一次发布是否继续推进，取决于 Flagger 周期性查询 Prometheus 得到的三个指标：请求成功率、平均响应时长、Pod 健康度；连续失败达到阈值就自动回滚。
- Devtron 从 base deployment chart 1.1 起内置了 `flaggerCanary.enabled` 开关，打开即自动生成 primary/canary 两套 Deployment、HPA、Service 与路由对象。
- 触发金丝雀的不是「部署了镜像」这件事，而是 PodSpec（image/command/ports/env/resources）、挂载为卷或注入为环境变量的 ConfigMap 与 Secret 发生变更。

## 导读

金丝雀发布真正难的地方不在「切 10% 流量」，而在于切完之后谁来判断该继续还是回滚、判断依据是什么、回滚动作谁来做。这篇文章用 Flagger + Istio 把这套判断循环自动化，并说明 Devtron 如何把它包装成一个 chart 开关。读者能拿到的是：Flagger 具体生成了哪些 Kubernetes 对象、它靠哪些指标做决策、以及从 `flaggerCanary.enabled=true` 到发布完成的完整链路。

---

TL;DR：用户可以部署应用，并把流量渐进地切到已部署的旧版本或新版本，或者先只放量给一部分用户，再由 Flagger 完成全量发布。

## 引言

在现代软件开发与持续交付的世界里，高效的部署策略对保证发布顺滑、把中断降到最低至关重要。金丝雀发布已经成为一种流行的做法：逐步放出新功能或更新，同时降低潜在问题带来的风险。

本文会深入讲金丝雀发布，并探讨 [Flagger](https://flagger.app/?ref=devtron.ai) 与 [Istio](https://istio.io/?ref=devtron.ai) 如何借助 [Devtron](https://devtron.ai/?ref=devtron.ai) 帮助组织实现可靠、可控的发布。

我们会拆解 Flagger 这个开源 Kubernetes Operator 的核心组件，以及它与强大的服务网格平台 Istio 的集成方式。借助 Flagger 与 Istio，组织可以把金丝雀发布流程自动化，做到无缝的流量切换与实时的应用健康监测。

## 理解 Flagger 与 Istio

[Flagger](https://github.com/fluxcd/flagger?ref=devtron.ai) 是一个渐进式交付工具，用于自动化运行在 Kubernetes 上的应用的发布流程。它把流量逐步切到新版本，同时度量指标、运行一致性测试，从而降低在生产环境引入新软件版本的风险。

我们可以用 Flagger 实现[金丝雀](https://devtron.ai/blog/canary-deployment-strategy/)、A/B 测试、[蓝绿](https://devtron.ai/blog/what-is-blue-green-deployment/)和流量镜像等部署策略。Flagger 可以与服务网格或 Ingress Controller 配合，自动化流量路由层面的部署策略。Flagger 还会分析发布过程——它可以查询 Prometheus、DataDog、CloudWatch 等，来评估新的部署。

[Istio](https://istio.io/latest/?ref=devtron.ai) 是一个开源服务网格平台，提供控制微服务之间如何通信与共享数据的能力。它的设计目标是在 Kubernetes、本地机房、云上或虚拟机上运行。

Istio 提供[流量管理](https://istio.io/latest/docs/concepts/traffic-management/?ref=devtron.ai)能力。Istio 的流量路由规则让你可以轻松控制服务之间的流量与 API 调用走向。Istio 的流量管理模型依赖随服务一起部署的 Envoy 代理。网格内服务收发的全部流量（数据面流量）都经由 Envoy 代理，因此无需改动任何服务，就能方便地引导和控制网格内的流量。

> 💡 **译注**：为什么这里要强调「业务代码零改动」？因为 Flagger 的整套机制建立在「路由规则是可以被外部程序改写的配置」这一前提上。Istio 把流量决策从应用里抽到了 Envoy 的配置（`VirtualService` / `DestinationRule`），Flagger 才有地方去改权重；如果流量是应用自己直连的，Flagger 无从下手。这也是选渐进式交付工具时必须先确认「流量入口是否可控」的原因。

## 执行金丝雀发布的前置条件

### 安装 Istio 与 Flagger

要走上可控、可靠发布这条路，我们首先安装 Istio 服务网格，并用 `kubectl` 在测试命名空间里启用它。此外，我们部署 Prometheus 来收集遥测与应用指标，Flagger 会用到这些指标做分析。

接着，我们部署一个负载生成器来模拟真实流量模式，让 Flagger 能基于生成的数据做出有依据的判断。

Istio 的安装使用默认 profile，详细步骤见[安装指南](https://istio.io/latest/docs/setup/install/istioctl/?ref=devtron.ai#install-istio-using-the-default-profile)。随后我们按[文档](https://docs.flagger.app/install/flagger-install-on-kubernetes?ref=devtron.ai)安装 Flagger，其中包括部署 flagger controller。

装好 flagger 与 Istio controller 之后，就可以开始用 flagger 做金丝雀发布了。

### 从金丝雀发布开始

从 Devtron 的 base deployment chart 1.1 版本起，我们引入了对 Flagger + Istio 金丝雀发布的支持。这一集成让组织可以在 Devtron 生态内无缝实施金丝雀部署，实现可控、可靠的软件发布。

在 Devtron 里，把 Flagger 与 Istio 结合使用，可以把组织的部署策略提升到新的效率水平，做到顺滑、可控、可靠的发布，同时缓解风险。

在 Devtron 中启用 Flagger + Istio 的金丝雀发布，只需把 `flaggerCanary.enabled` 的值设为 `true`（该支持适用于 chart 类型为 "Deployment" 的场景）。Flagger 会创建一个名为 CANARY 的自定义资源对象，由它来编排发布流程。

部署更新版本的应用时，Flagger 会把流量逐步切到金丝雀，同时度量请求成功率与平均响应时长。

如果需要更好地控制金丝雀发布，可以在 `flaggerCanary.analysis` 里配置分析参数。这样可以指定流量切分的步长（step weight），以及分析继续进行到多大的流量权重为止（max weight）。

在金丝雀发布过程中，你可以启用负载测试来产生流量，Flagger 会据此度量请求成功率。

如果你需要指定 header、`corsPolicy` 规则或声明 gateway，Flagger 会把这些内容创建或添加到目标 `VirtualService` 与 `DestinationRule` 上。

基础配置完成后，保存配置，就可以继续构建并部署应用了。

默认情况下，flagger 会生成以下 Kubernetes 对象：

- `deployment/<targetRef.name>-primary`
- `hpa/<autoscalerRef.name>-primary`
- `<service.name>.<namespace>.svc.cluster.local`，selector 为 `app=<name>-primary`
- `<service.name>-primary.<namespace>.svc.cluster.local`，selector 为 `app=<name>-primary`
- `<service.name>-canary.<namespace>.svc.cluster.local`，selector 为 `app=<name>`
- VirtualService
- DestinationRule

金丝雀部署由以下任一对象的变更触发：

- Deployment 的 PodSpec（容器镜像、command、ports、env、resources 等）
- 以卷挂载或映射为环境变量的 ConfigMap
- 以卷挂载或映射为环境变量的 Secret

Flagger 检测到 deployment revision 发生变化，就会启动一轮新的发布。

金丝雀分析周期性运行，直到达到最大流量权重或迭代次数上限。每次运行时，Flagger 会调用 webhook、检查指标；一旦达到失败检查的阈值，就停止分析并回滚金丝雀。

下图是一次金丝雀发布期间，流量在 primary 与 canary 两套工作负载之间的分配关系：

{{< figure src="/images/posts/cncf/494-canary-deployment-with-flagger-and-istio-on-devtron/01-canary-split.svg"
    caption="Flagger 改写 Istio VirtualService 的权重，Envoy 按权重把流量分给 primary（稳定版）与 canary（新版本）；分析失败时权重直接归零，流量全部退回 primary。" >}}

## 自动化的金丝雀分析

Flagger 实现的是一个控制循环：在度量 HTTP 请求成功率、请求平均时长与 Pod 健康度的同时，逐步把流量切到金丝雀。

想更清楚地了解 canary release 与 flagger 配合的工作方式，请参考[文档](https://docs.flagger.app/usage/how-it-works?ref=devtron.ai)。

canary 对象创建好之后，你就可以发起金丝雀发布流程，享受可控、可靠部署带来的好处。

下图是这个控制循环的判断路径——每一轮都要先过指标检查，才决定是继续加权重还是回滚：

{{< figure src="/images/posts/cncf/494-canary-deployment-with-flagger-and-istio-on-devtron/02-flagger-loop.svg"
    caption="Flagger 的自动分析循环：加权重后查询 Prometheus，指标达标则进入下一轮，连续失败则把权重归零并回滚。" >}}

### 金丝雀发布流程

canary 对象创建后，Flagger 的自动化系统会检测到新版本应用的存在，并启动金丝雀发布流程。

**Canary 已发起**——canary 检测到应用的新版本，通过控制目标应用的流量来启动金丝雀流程。

**金丝雀流程已启动**——canary 创建了新版本的 Pod，并开始分析打到新版本上的请求。

**由 FlaggerCanary 创建的 Istio VirtualService**——在底层，flagger 正是利用 Istio 的 `VirtualService` 来完成流量切换的。

金丝雀发布成功后，我们可以在 canary 对象上看到如下事件。

## 小结

Flagger 把金丝雀发布流程自动化得无可挑剔，带来的体验相当顺滑。随着 devtron base deployment chart 对 flaggerCanary 的支持，开发者现在可以非常方便地通过金丝雀策略完成部署。devtron 提供了应用相关全部对象与事件的完整视图，把部署流程简化到了极高的程度。

---

## 总结

- **分工清晰**：Flagger 只负责「什么时候把权重改到多少」，真正的转发由 Istio 的 Envoy 完成；两者通过 `VirtualService` / `DestinationRule` 交接，应用不改代码。
- **决策有据**：继续还是回滚不是靠人工看板，而是每轮查询 Prometheus 得到的成功率、平均响应时长与 Pod 健康度，超过失败阈值即自动回滚。
- **触发条件是 revision 变更**：镜像、command、ports、env、resources，以及被挂载或注入的 ConfigMap / Secret 都在监听范围内——所以只改配置也会触发一轮金丝雀。
- **两套工作负载并存是常态**：`-primary` 承载稳定流量，`-canary` 承载新版本，`hpa` 也按 `-primary` 复制一份，资源开销要提前计入容量规划。
- **平台侧收益在开关化**：Devtron 把上述复杂度收敛成 `flaggerCanary.enabled=true` 加 `flaggerCanary.analysis` 两个配置面，代价是 chart 版本需要 ≥ 1.1 且只覆盖 `Deployment` 类型。
