# 把 KubeRay 捐给 CNCF

> 原文标题：Donating KubeRay to CNCF
> 原文链接：https://www.cncf.io/blog/2026/11/10/donating-kuberay-to-cncf/
> 发布日期：2026-11-10

---

## 核心要点

- KubeRay 正式加入 CNCF（sandbox），补上 PARK 栈（PyTorch、AI 模型、Ray、Kubernetes）在 Linux Foundation 治理下最后缺席的一块拼图。
- 它提供三个 CRD：`RayCluster` 管集群全生命周期，`RayJob` 为批处理/训练/RL 临时建群并在结束后销毁，`RayService` 支撑 Ray Serve 的长生命周期在线推理。
- `RayJob` 用完即毁的模式专门用来提高 GPU/TPU 这类稀缺加速器的利用率，而非长期占用。
- 与现有生态的集成点明确：OpenTelemetry/Prometheus/Fluent Bit 做可观测，Kueue/Volcano/KAI 做 gang scheduling 与租户配额，mTLS + NetworkPolicy 做隔离。
- Spotify 用它在 GKE 上支撑内部机器学习平台 Hendrix；Hark 用它跑多模态 AI 与 agentic 工作流。
- 下一步是 KubeCon NA 2026 的 BoF 讨论路线图，并继续在 `#kuberay` 频道与双周例会上推进社区协作。

## 导读

一篇项目捐赠公告，信息价值集中在两处：一是 KubeRay 到底抽象了 Ray 的哪些运维细节（三个 CRD 的分工），二是它为什么需要 CNCF 而不是继续留在单一厂商的项目里。答案在"PARK 栈"这个词里——PyTorch 和 Ray 已经在 PyTorch Foundation 下，Kubernetes 在 CNCF 下，KubeRay 是唯一还悬浮在外的连接件。文章后半段的生态集成清单，实际上是给平台团队的一份"你现有的哪些工具可以直接复用"的对照表。

---

PARK 栈（PyTorch、AI 模型、Ray 和 Kubernetes）正在成为生产级 AI 事实上的开源标准。在这个栈里，[KubeRay](https://github.com/kuberay-project/kuberay) 已成为连接"基于 Ray 构建的可扩展 AI 应用"与"Kubernetes 的计算编排"之间的桥梁。

PARK 栈几乎每一个核心部件都已经在 Linux Foundation 之下：PyTorch 和 Ray 通过 PyTorch Foundation，Kubernetes 通过云原生计算基金会（CNCF）。KubeRay 是此前缺失的那一块。

今天我们宣布，KubeRay 将加入 CNCF，从而把整个 PARK 栈都纳入 Linux Foundation 治理，让团队可以完全信任它的中立性与开放性。

## 在 Kubernetes 上扩展 Ray 集群

KubeRay 是一套强大的开源工具集与 Kubernetes operator，用于在云原生基础设施上无缝运行由 Ray 驱动的分布式 AI、机器学习和 Python 工作负载。随着分布式 AI 工作负载成为云原生的核心构件，KubeRay 弥合了 Python 优先的 AI 框架与 Kubernetes 原生基础设施之间的鸿沟。

KubeRay 提供三个 Kubernetes 自定义资源定义（CRD），用于在生产环境中扩展和运行 Ray 工作负载：

- **RayCluster：** 在 Kubernetes 上运行 Ray 的基础构建块。`RayCluster` 管理 Ray 集群的完整生命周期，自动化 head 与 worker Pod 的供给、健康检查、全局控制服务（Global Control Service，GCS）的容错，以及与 Ray Autoscaler 协同的动态自动扩缩。
- **RayJob：** 专为批处理、分布式训练和强化学习（RL）工作负载打造。`RayJob` 会自动创建一个临时的 `RayCluster`，在集群就绪后提交 Ray 作业，并在完成后拆除集群，以最大化计算与加速器的利用率。
- **RayService：** 面向基于 Ray Serve 的长生命周期、高可用在线推理。`RayService` 同时管理底层的 `RayCluster` 与 Ray Serve 的 deployment graph，从而为生产 AI 服务提供零停机滚动升级、自动故障切换和无缝流量路由。

这些自定义资源共同构成企业在 Ray 与 Kubernetes 之上构建现代机器学习平台的基础。例如 Spotify 这样的终端用户就用 KubeRay 扩展其内部机器学习平台 Hendrix——该平台在 GKE 上用 Ray 训练和微调 Spotify 的机器学习模型。

> 💡 **译注**：三个 CRD 的分工不是"三种规模"，而是三种**生命周期语义**。`RayCluster` 是长期存在、可以反复提交任务的资源池；`RayJob` 把"建群—跑完—拆群"打包成一次原子操作，因此 GPU 只在真正算的时候被占用，这对排队等卡的组织是成本关键；`RayService` 则把 Ray Serve 的 deployment graph 纳入协调循环，滚动升级时新旧版本的 Serve 副本交替承接流量，这才是"零停机"能成立的原因。选错 CRD 的典型症状是：用 `RayCluster` 跑一次性训练任务，结果集群空转吃钱；或者用 `RayJob` 承载在线推理，每次请求都要等一次建群。

"大规模运行多模态 AI 工作负载，需要一个把 Python 优先的 AI 与 Kubernetes 紧密集成的平台。KubeRay 就是那座桥，帮助我们稳定地扩展并管理复杂的 agentic 工作流。在 Hark，这正是我们使用它、也是我参与贡献的原因：我希望帮助更多构建者放心地扩展生产 AI。"

—— Kai-Hsun Chen，Hark AI 基础设施负责人

## 壮大 KubeRay 生态

除了核心的集群生命周期管理，KubeRay 被广泛采用的另一个原因是它与其它 CNCF 项目以及更广泛的云原生生态集成得很深。KubeRay 不去重新发明基础设施原语，而是直接接入平台团队已经在用的工具：

- **用 OpenTelemetry、Prometheus 和 Fluent Bit 做可观测：** Ray 在指标管线内部使用 OpenTelemetry，并以 Prometheus 格式暴露指标，使运行 KubeRay 的平台团队能把集群利用率、任务执行情况和 Ray Serve 延迟与既有 Kubernetes 基础设施放在一起监控。再配合 Fluent Bit 做轻量日志采集与转发，运维人员可以轻松聚合跨临时集群与长期集群的分布式 worker 与作业日志。
- **用 Kueue、Volcano 和 KAI 做批调度与配额管理：** 当组织要在稀缺的 GPU 与 TPU 资源上扩展分布式训练时，KubeRay 与不同调度器原生集成，把 Kubernetes 原生的作业排队能力带给 `RayJob` 和 `RayCluster`。这实现了 gang scheduling（全有或全无的 Pod 放置）、多租户资源配额、优先级抢占和拓扑感知调度。
- **工作负载安全与隔离：** 随着 AI 工作负载规模扩大，健壮的安全与多租户能力变得至关重要。KubeRay 提供了用自动化 mTLS 与 Kubernetes 网络策略来保护 Ray 集群的基础。

{{< figure src="/images/posts/cncf/1657-donating-kuberay-to-cncf/01-kuberay-ecosystem.svg"
    caption="KubeRay 在栈中的位置：向上把 RayCluster / RayJob / RayService 三种生命周期语义暴露给平台团队，向下复用 OpenTelemetry、Prometheus、Fluent Bit 做可观测，复用 Kueue、Volcano、KAI 做调度与配额，并用 mTLS 与 NetworkPolicy 做隔离。" >}}

## 接下来

KubeRay 迄今为止的成功归功于其快速增长的社区成员——我们要感谢每一位为 KubeRay 做出贡献的人。

成为 CNCF sandbox 项目只是 KubeRay 在开放、厂商中立治理下新篇章的开始，我们很希望你能参与其中。

如果你在 KubeCon NA 2026 现场，欢迎来我们的 [Birds of a Feather（BoF）](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1345967)场次与 KubeRay 维护者见面，讨论路线图、分享生产用例，并一起塑造 Kubernetes 上 Ray 的未来。Hark 也会[做一场分享](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1337241)，讲他们如何用 KubeRay 支撑多模态 AI 用例。

你也可以在 [CNCF](https://cncf-slack.netlify.app/) 或 [Ray Slack 工作区](https://www.ray.io/join-slack)的 `#kuberay` 频道与社区联系，并参加我们的[双周社区例会](https://zoom-lfx.platform.linuxfoundation.org/meetings/ray)。

---

## 总结

- **捐赠的动机是治理闭环，不是融资叙事。** PARK 栈其余三块都已归属 Linux Foundation，KubeRay 留在外面会让"中立性"这条主张出现缺口；补上之后，采用者不必再担心某个单一厂商对 Ray-on-Kubernetes 路线的影响力。
- **三个 CRD 对应三种生命周期，选型错误是主要成本风险。** 长期资源池用 `RayCluster`，一次性算力用 `RayJob`（跑完即拆，提升加速器利用率），在线推理用 `RayService`（滚动升级 + 自动故障切换）。
- **集成优于自建。** 可观测交给 OpenTelemetry/Prometheus/Fluent Bit，调度与配额交给 Kueue/Volcano/KAI，隔离交给 mTLS 与 NetworkPolicy——平台团队基本可以沿用已有的工具链和策略。
- **当前状态是 sandbox。** 公告本身没有承诺具体版本或 GA 时间，路线图要在 KubeCon 的 BoF 上讨论，参与渠道是 `#kuberay` 频道与双周例会。
- **生产证据已经存在：** Spotify 的 Hendrix 平台在 GKE 上用 Ray + KubeRay 训练与微调模型，Hark 用它跑多模态与 agentic 工作流。
