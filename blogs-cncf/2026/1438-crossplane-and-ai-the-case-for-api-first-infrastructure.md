# Crossplane 与 AI：为什么基础设施必须是 API 优先的

> 原文标题：Crossplane and AI: The case for API-first infrastructure
> 原文链接：https://www.cncf.io/blog/2026/03/20/crossplane-and-ai-the-case-for-api-first-infrastructure/
> 发布日期：2026-03-20
> 原文作者：Ana Margarita Medina（CNCF Ambassador）

---

## 核心要点

- 瓶颈已经从「写代码」转移到 `git push` 之后的一切：基础设施供给、策略执行、day-two 运维、漂移、合规与跨团队协调。
- 这不是工具问题而是架构问题——**AI 需要 API，不需要 UI**，而绝大多数平台今天仍是为人设计的界面。
- 声明式控制回路把系统压成三要素：`spec` 里的期望状态、`status` 里的实际状态、以及在执行点强制的策略。
- Agent 接上控制平面后只需做四件事：发现资源类型、读 `status`、`watch` 变更、提交声明式意图；收敛逻辑交给 controller。
- Crossplane 2.0 的关键变化是 compositions 可以包含**任意** Kubernetes 资源，不再局限于托管基础设施，因此单个复合 API 能同时供给基础设施、部署应用、配置网络与可观测性。
- `Operation` 类型（如 `CronOperation`）把定时升级、备份、维护变成一等 API 对象，运行手册不再是隐藏知识。

## 导读

这篇文章的论点很集中：AI 辅助编程把代码产出提速之后，真正的卡点暴露在部署与运维侧，而那些环节今天的形态是为人设计的——Git 里一套期望状态、云厂商里一套实际状态、策略埋在流水线配置里、组织知识存在没人读的 wiki 上。人类靠互相补位把这套不一致抹平了，Agent 做不到。作者给出的解法不是再做一个工具，而是把整个平台收敛成单一的、机器可读的 API 面，让 Crossplane 的调谐循环负责收敛、让 RBAC 与准入控制在执行点强制策略。文中还给出了 Crossplane 2.0 的两个关键能力（全栈 compositions、Operation 类型）和一份务实的落地顺序。对正在评估「Agent 到底能不能碰生产」的团队，这篇提供了把问题从「信任」转成「接口」的思路。

---

AI 辅助开发已经改变了工程师编写和提交代码的方式。但写代码不再是瓶颈。瓶颈是 `git push` 之后发生的一切。

从基础设施供给、策略执行、day-two 运维、漂移、合规，到跨团队协调。这些仍然需要多个步骤，而且没有哪个新工具能解决它。这是一个架构问题。**AI 需要的是 API，不是 UI**，而大多数平台仍然不是那样构建的。

## 当下的平台

和几乎任何组织聊，你都会听到同一套话：期望状态住在 Git 里，实际状态住在云厂商那里。策略被埋在流水线配置里。组织知识存在于没人读的 wiki 上，以及那些终将离职的工程师脑子里。

这套做法至今还能运转，是因为人靠人来消化上下文切换和非正式协调。人填补空缺、提出该问的问题、在系统之间翻译意图。

但在 AI Agent 被嵌入组织的世界里，这套工作流会崩掉。Agent 会撞墙，不是因为它能力不够，而是因为平台不是为程序化访问构建的。它是为能够弥补不一致性的人构建的。

Agent 需要一个统一的、结构化的、机器可读的接口。它们需要显式的治理规则、可读的历史模式、可发现的依赖关系。没有这套结构，自主性就停在那里。

> 💡 **译注**：为什么说「Agent 撞墙不是能力问题」这件事值得认真对待？因为人类协作里大量环节靠的是**默契补位**——wiki 过时了，老员工知道去问谁；流水线里少一步，值班的人凭经验补一个手工命令。这些都不是系统能力，而是人的带宽。Agent 没有这个带宽，它只能看见系统显式暴露的东西：`status` 里没有的信息它读不到，API 没声明的依赖它发现不了。所以「为 Agent 改造平台」的实际含义不是加个 LLM 界面，而是把原本只存在于人脑里的隐性规则写成系统可读的结构。

## 构建在声明式控制之上的平台

Kubernetes 引入了一个简单但强大的控制模式，彻底改变了这一点。每个资源遵循一致的 schema：

```yaml
apiVersion: example.crossplane.io/v1
kind: Database
metadata:
  name: user-db
spec:
  engine: postgres
  storage: 100Gi
```

期望状态住在 `spec` 里，实际状态反映在 `status` 里，controller 观察两者的差异并持续调谐。这种调谐是一致的、自动的；不需要人来协调收敛过程。

Crossplane 把这个模型从容器扩展到了所有基础设施和应用：云数据库、对象存储、网络、SaaS 系统、集群，以及自定义的平台 API。结果不只是「基础设施即代码」，而是把整个平台、基础设施和应用变成**一个 API**。这个区别很重要。

让它真正在实践里成立的三个核心要素：

- **期望状态（desired state）：** 我们认为世界应该是什么样子的声明式描述。*（例：前端服务应该有 3 个副本，每个 2 GB 内存。）*
- **实际状态（actual state）：** 基础设施中实际存在什么的运维现实。*（例：前端服务有 2 个健康副本，1 个 pending。）*
- **策略（policy）：** 约束操作的规则与治理。*（例：生产环境变更需要在太平洋时间 9:00–17:00 之间审批。）*

Controller 持续在期望状态与实际状态之间调谐，而策略在执行点被强制，而不是留给人工评审。上下文因此成为系统的一部分，而不是系统之外的东西。

下图是这条回路的形状——Agent 只占最左边一格，其余全部由控制平面负责：

{{< figure src="/images/posts/cncf/1438-crossplane-and-ai-the-case-for-api-first-infrastructure/01-control-loop.svg"
    caption="声明式控制回路：Agent 提交声明式意图，controller 持续调谐并把实际状态写回 status，Agent 通过读 status 而不是调工具来获知进展。" >}}

## 为什么这个模型适合 Agent

与 Crossplane 管理的平台交互的 AI Agent，不需要跨多个系统编排工作流。它只与一个 API 面交互。

它可以通过 Kubernetes API 发现资源类型，检查 `status` 字段获取实时运行状态，`watch` 资源的变化事件，并提交声明式意图。由于调谐负责机械性的执行，Agent 不需要协调逐步逻辑；它只声明意图，让 controller 负责收敛。

这种关注点分离至关重要。Controller 处理机械细节，Agent 专注于更高层的推理。没有控制平面，Agent 会变成脆弱的编排器；有了控制平面，Agent 成为声明式的参与者。

当整个平台都可以通过一个一致、统一的 API 访问时，Agent 就拥有了它需要的一切。不需要 Slack 消息，也不需要口口相传的内部知识。

## 在执行点做策略

在碎片化的平台里，治理要靠一堆流程来落地：评审、工单、Slack 线程。在 Kubernetes 原生的控制平面里，治理是架构性的。

RBAC 控制谁能操作。准入控制器在变更被持久化之前做校验。OPA、Kyverno 这类策略引擎在运行时强制约束。Crossplane 的 compositions 把组织模式直接编码进 API。每一次变更都走同一条强制路径，没有隐藏的审批步骤，没有未文档化的例外通道。

这为 Agent 彻底消除了模糊地带。系统定义了什么是允许的。Agent 在清晰定义的边界内运作，而平台自动强制这些边界。

> 💡 **译注**：为什么「治理是架构性的」比「治理靠流程」对 Agent 更关键？流程型治理要求参与者理解流程存在——知道要开评审、知道该找谁批、知道有例外通道可以走。这些对人类是常识，对 Agent 是必须被显式告知的隐藏状态，而这个状态无法被穷举。架构型治理把同样的约束落到 RBAC 和准入链路上，于是 Agent 即使「不知道」规则也不会绕过它：越界请求在 API server 就被拒绝，失败是即时且可见的。换句话说，可靠性不是靠 Agent 更聪明，而是靠错误无处可藏。

## Crossplane 2.0：全栈控制

在 Crossplane 2.0 中，compositions 可以包含任意 Kubernetes 资源，而不只是托管基础设施。这意味着单个复合 API 可以同时供给基础设施、部署应用、配置网络、搭建可观测性、定义运维工作流——全部在一处完成。

```yaml
apiVersion: platform.acme.io/v1
kind: Microservice
metadata:
  namespace: team-api
  name: user-service
spec:
  image: acme/user-service:v1.2.3
  database:
    engine: postgres
    size: medium
  ingress:
    subdomain: users
```

在这个抽象背后，可能是 RDS 实例、安全组、Deployment、Service、Ingress 规则和监控资源。对人类开发者或 AI Agent 来说，它就是**一个 API**。正是这种一致性，让自动化能够安全地扩展。

下图对比了这个抽象的两面：

{{< figure src="/images/posts/cncf/1438-crossplane-and-ai-the-case-for-api-first-infrastructure/02-composite-fanout.svg"
    caption="一个 Microservice 复合 API 背后扇出到五类真实资源：Crossplane 把跨云、跨层的组合收敛成单一 schema，Agent 只需理解最上层的这一个。" >}}

Day-two 运维遵循同样的模式。Crossplane 的 `Operation` 类型把声明式控制带到了定时升级、备份、维护和事件驱动自动化：

```yaml
apiVersion: ops.crossplane.io/v1alpha1
kind: CronOperation
metadata:
  name: weekly-db-maintenance
spec:
  schedule: "0 2 * * 0"
  operationTemplate:
    spec:
      pipeline:
        - step: upgrade
          functionRef:
            name: function-database-upgrade
```

运维工作流现在是一等 API 对象。Agent 可以检查它们、触发它们、观察它们的状态、提出修改建议。不再需要隐藏的运行手册。

## 从哪里开始

这不需要推倒重来的迁移。先把核心基础设施纳入声明式控制。你现有的资源不需要被替换，它们只需要被统一到一个一致的 API 背后。

对使用 AI 辅助开发的团队来说，工程师表达意图并快速迭代，工具加速实现。当部署与发布解耦——变更藏在 feature flag 后面发布、系统持续向期望状态调谐——平台必须是确定性的、能自我纠正的，而不是依赖某个人恰好发现漂移、或恰好在正确的时间执行了正确的命令。

这就是声明式控制平面所提供的东西。Crossplane 确保意图有一个安全、结构化、确定性的落点。没有它，AI 永远只是被外挂在以人为中心的工作流上；有了它，Agent 成为基础设施运维的一等参与者。

而这一切都始于一个一致的 API。要开始，可以先看 [Crossplane 文档](https://docs.crossplane.io/latest/get-started/)，或者参加[社区会议](https://zoom-lfx.platform.linuxfoundation.org/meetings/crossplane?view=month)，也可以看看 [CNCF 的 Cloud Native Live：Crossplane 2.0——面向平台工程的 AI 驱动控制回路](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cloud-native-live-crossplane-20-ai-driven-control-loops-for-platform-engineering/)。

---

## 总结

- **问题的位置变了**：AI 让「写代码」变便宜，于是成本全部暴露在代码之后的多步流程上；这个流程没有单点可以靠换工具解决，因为它是一个接口一致性问题。
- **控制回路是 Agent 友好的最小结构**：`spec` / `status` / 调谐 三者构成一个 Agent 无需理解实现细节就能参与的契约——声明意图、读状态、等收敛，不需要知道中间调了多少个云 API。
- **关注点分离决定 Agent 稳不稳**：让 Agent 当编排器，它必须知道每一步的顺序与失败处理；让它当声明式参与者，它只需要表达结果。前者脆弱，后者可扩展。
- **策略必须在执行点而非流程里**：流程型治理依赖参与者「知道规则」，而这对 Agent 是不可穷举的隐藏状态；RBAC 与准入控制让违规在 API 层就失败。
- **Crossplane 2.0 的实质是抽象层级的提升**：compositions 覆盖任意资源后，单个复合 API 可以把基础设施、应用、网络、可观测性一起收进一个 schema，这是自动化能安全放大规模的前提。
- **落地顺序是「先收编再统一」**：不需要迁移已有资源，先把核心基础设施放到声明式控制下，让它们统一到一个一致的 API 背后。

一句话概括：想让 Agent 上生产，先给它一个**能声明意图、能读回状态、能被执行点拦住**的 API。
