# 用 kgateway 推进开源网关

> 原文标题：Advancing Open Source Gateways with kgateway
> 原文链接：https://www.cncf.io/blog/2025/02/05/advancing-open-source-gateways-with-kgateway/
> 发布日期：2025-02-05
> 原文作者：Lin Sun

---

## 核心要点

- Solo.io 在 KubeCon NA 2024 宣布把 Gloo Gateway 捐给 CNCF；2024 年 11 月仓库迁至 k8sgateway，随后项目更名为 **kgateway**。
- 因孵化项目的尽职调查周期太长，项目选择**先以 CNCF Sandbox 身份捐赠**（issue #319），再走后续评审。
- 首次治理投票：10 位有投票权的维护者（含 Solo.io 之外的 4 位）中 9 票赞成治理提案，投票过程用 git-vote bot 保证透明。
- 路线图三块：面向 AI 工作负载的流量控制、为 ambient mode 的 Istio 提供 L7 waypoint、以及保持可扩展性。
- kgateway 已提交两个声明式 API 的增强提案，用于把流量路由到 LLM 供应商并施加密钥管理、备用 LLM、prompt guard/enrichment 等策略。
- Gloo 开源仓库在过渡期仍保留，但后续版本计划将其弃用，把开源投入全部集中到 kgateway。

## 导读

把一个成熟商业公司主导的网关项目捐给基金会，难点从来不在代码，而在治理：谁能投票、谁有否决权、旧仓库怎么退场。Gloo Gateway 是基于 Envoy 的网关里部署量最大的一批，Solo.io 决定把它交给 CNCF，并在几个月内完成了改名、建治理、跑通第一次投票。这篇文章讲的是这段过渡期的具体进度，以及项目对 AI 工作负载和 Istio ambient mode 这两个方向的押注。对正在选型南北向/东西向网关的团队来说，值得关注的是它选择 Sandbox 而非 Incubation 的务实路线，以及 L7 能力如何以 waypoint 的形式插进 ambient 架构。

---

在 KubeCon NA 2024 上，[Solo.io 宣布](https://www.youtube.com/watch?v=psZi_T1np4U)有意把 [Gloo Gateway 开源项目](https://github.com/solo-io/gloo)捐赠给 CNCF，以惠及更广泛的云原生生态。如果你还不熟悉 Gloo Gateway：它是目前市场上最成熟、部署最广泛的基于 Envoy 的网关，构建在开源与开放标准之上，原生支持 Kubernetes，并实现了 Kubernetes Gateway API。今天，我们想同步一下自那次宣布以来的若干进展。

## 什么是网关，为什么要把 Gloo Gateway 捐给 CNCF？

如果你在用 Kubernetes，那多半需要一个网关来控制进出集群的流量。网关是 Kubernetes 生态里的关键组件——这也正是 Kubernetes 社区在吸取 Ingress API 与 Istio 的经验教训后，共同制定 [Gateway API](https://gateway-api.sigs.k8s.io/) 的原因。随着 AI 工作负载的增长，以及控制调用 LLM 供应商的流量与成本的需求上升，网关在控制和保护「全方向流量」——南北向、东西向或服务间通信——上扮演着更关键的角色。

尽管 Gloo Gateway 是当下最成熟、功能最丰富的基于 Envoy 的网关，但我们相信在厂商中立（vendor-neutral）的治理之下，项目的采用率和生态集成会达到新的高度。把项目捐给 CNCF 会扩大贡献者基础、促进跨组织的创新，并为全球多元的 CNCF 用户社区提供一个久经考验、功能丰富、厂商中立的网关项目。

## 项目进展

2024 年 11 月，作为捐赠的准备工作，我们把 Gloo 开源仓库迁移到了 k8sgateway 仓库。在与 CNCF TOC、Kubernetes SIG-Network 以及指导委员会负责人合作之后，我们把项目更名为 [kgateway](https://kgateway.dev/)。

### 捐赠给 CNCF

考虑到 Gloo 庞大的采用者基础，我们认为 kgateway 符合 CNCF 孵化（Incubation）项目的条件。但由于孵化项目的尽职调查流程漫长，我们决定[改为以 CNCF Sandbox 项目身份捐赠](https://github.com/cncf/sandbox/issues/319)。我们期待与 CNCF TOC 和 TAG Network 的负责人一起完成接下来的 Sandbox 评审。

### 开放治理

我们与维护者社区紧密合作，为项目建立了治理机制：既奖励维护者身份，又确保没有任何单一公司拥有控制性股权。借助 git-vote bot 保证透明度，我们成功举行了第一次治理投票。在 10 位有投票权的成员（其中 4 位是 Solo.io 之外的维护者）中，有 9 位对[治理提案 PR](https://github.com/kgateway-dev/community/pull/19) 投了赞成票：

### 开发重点

除了重命名项目、招募维护者、建立治理之外，我们还专注于：

1. **厂商中立**：构建可构建、厂商中立的产物（artifacts），计划在未来几周内发布。
2. **提升开发速度**：为 PR 建立健壮的流水线检查，包括 lint、Kubernetes Gateway API 一致性测试和端到端测试。
3. **可扩展性**：确保项目保持高度可扩展，这与 kgateway 和 Envoy 的核心设计原则一致。

在此感谢我们的核心维护者与贡献者，是他们为创新打下了这个坚实的基础。

### Gloo 开源仓库

你可能会注意到 Gloo 开源仓库仍然存在。这是过渡期的临时安排。考虑到 Gloo 庞大的开源用户基础，我们理解从 Gloo 迁移到 kgateway 需要时间。在接下来的版本中，我们计划弃用 Gloo 仓库，把全部开源精力集中到 kgateway 上。

## kgateway 路线图

我们的目标是让 kgateway 成为全方向流量——南北向、东西向或服务间通信——最受欢迎的网关。除了实现最新的 Kubernetes Gateway API 特性，我们优先投入的方向是：

### 面向 AI 工作负载的流量控制

当 AI agent 这类工作负载跑在 Kubernetes 集群上时，会出现这些问题：

- 它们如何安全地连接 OpenAI、Gemini 这类 LLM 服务？
- 这些服务是本地的还是外部的，是否按用量计费？
- 凭证和备用 LLM 应该怎么管理？
- 你是想让每位开发者都在自己的 AI 工作负载里各写一套 prompt guard 和 enrichment 吗？

kgateway 通过两个拟议的声明式 API 来简化这些挑战：一边把流量路由到 LLM 供应商，一边施加密钥管理、备用 LLM、prompt guard 或 enrichment 等高级策略。更多信息请参阅[增强提案](https://github.com/kgateway-dev/kgateway/pull/10495/files)。

由 Kubernetes SIG-Network 发起的 [Gateway API Inference 扩展](https://gateway-api-inference-extension.sigs.k8s.io/)专注于用推理专用的路由扩展来增强 Kubernetes Gateway API。它引入了「InferencePool」的概念（由一个或多个推理 Pod 组成），让应用开发者可以按 AI 工作负载的需求有效地路由请求。Daneyon Hanson 一直主导我们在推理扩展上的[工作](https://github.com/kgateway-dev/kgateway/pull/10420)，我们也很自豪地看到他因此被提名为 Gateway API Inference 扩展项目的维护者。

### 为 ambient mode 下的 Istio 提供高级七层能力

Ambient mode 把 Istio 的功能拆成安全覆盖层（ztunnel）和七层处理层（waypoint）。当 kgateway 充当 waypoint 代理时，用户可以拿到请求改写、重试、以及为连接 LLM 服务的 AI 工作负载做流量控制等高级 L7 能力。这种可插拔性保证了南北向流量与服务间流量在运维体验上的一致性。同时担任 Istio 与 kgateway 维护者的 Steven Landow 正在主导[这项工作](https://github.com/kgateway-dev/kgateway/issues/10453)。

下图示意 ambient mode 下流量的分层：ztunnel 负责 L4 的加密覆盖，L7 处理则按需交给作为 waypoint 的 kgateway。

{{< figure src="/images/posts/cncf/1113-advancing-open-source-gateways-with-kgateway/01-ambient-waypoint.svg"
    caption="ambient mode 的两层结构：ztunnel 为所有 Pod 提供 mTLS 覆盖，只有需要 L7 策略的流量才被引导到 kgateway 这个 waypoint，因此非 L7 路径的开销保持很低。" >}}

> 💡 **译注**：为什么 kgateway 要挤进 ambient mode 做 waypoint？因为 ambient 把「加密」和「策略」拆成了两层：ztunnel 是每节点一个的 L4 组件，只做 mTLS 与基本鉴权，便宜但不能理解 HTTP；一旦你要改写请求头、做重试、或者按模型名把请求路由到不同 LLM，就必须有一层 L7 代理来处理，这层就是 waypoint。Istio 自己提供 waypoint 实现，但架构上允许替换成别的代理——kgateway 的机会就在这里：它本身已经是 Envoy 之上的网关，同时懂 Gateway API 和南北向的场景，把同一个数据面复用到东西向，就能让运维在南北向和东西向之间共享同一套策略与经验。反过来说，这也是对 Istio 生态的一个压力测试：waypoint 是否真的可插拔。

想了解更多的路线图计划或提出更新建议，请参阅我们的[路线图文档](https://github.com/kgateway-dev/community/blob/main/ROADMAP.md)。

## 参与进来

你有兴趣探索 kgateway，或者你已经是 Gloo Gateway 的用户？我们很想听到你的声音，一起塑造 kgateway 的未来。如果前沿的云原生项目让你兴奋，欢迎作为贡献者加入我们！可以通过以下方式联系我们：

- [CNCF Slack](https://cloud-native.slack.com/)（[#kgateway 频道](https://cloud-native.slack.com/archives/C080D3PJMS4)）
- [社区会议](https://calendar.google.com/calendar/u/1?cid=ZDI0MzgzOWExMGYwMzAxZjVkYjQ0YTU0NmQ1MDJmODA5YTBjZDcwZGI4ZTBhZGNhMzIwYWRlZjJkOTQ4MzU5Y0Bncm91cC5jYWxlbmRhci5nb29nbGUuY29t)
- 我们的 [GitHub 仓库](https://github.com/kgateway-dev/kgateway)

让我们一起把 kgateway 做成云连接的未来！

---

## 总结

- **改名不是重点，治理才是**：项目把「没有单一公司控股」写进了章程，并用 git-vote bot 把首次投票过程公开——这比任何路线图宣言更能说明捐赠的诚意。
- **选 Sandbox 而非 Incubation 是务实选择**：孵化项目的尽职调查周期长，先用 Sandbox 把项目和治理跑起来，对已有大量采用者的项目来说时间成本更低。
- **过渡期双仓库是刻意的**：Gloo 仓库保留是为了给存量用户留迁移窗口，但官方已明确后续会弃用，新投入不应再基于 Gloo。
- **两条主线的共同点是「同一个数据面」**：AI 流量控制靠声明式 API 把 LLM 路由策略前置到网关，ambient waypoint 则是把同一套 L7 能力复用到东西向。
- **可插拔 waypoint 值得观察**：它既验证 Istio ambient 的开放程度，也决定 kgateway 能否从「南北向网关」扩展成「全方向网关」。
