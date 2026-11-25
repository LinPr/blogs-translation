# 为什么只给 agent 做沙箱还不够

> 原文标题：Why sandboxing your agent is not enough
> 原文链接：https://www.cncf.io/blog/2026/07/07/why-sandboxing-your-agent-is-not-enough/
> 发布日期：2026-07-07
> 原文作者：Lin Sun（Solo.io，CNCF Ambassador）

---

## 核心要点

- `agent-sandbox`（Kubernetes SIG Apps 旗下）解决的是「如何安全地运行 agent」：Sandbox CRD 加控制器，提供 agent 身份、可跨重启的持久存储、沙箱 pod 生命周期管理与隔离。
- `agent-substrate`（目前是独立项目）解决的是「如何既安全又高效地大规模运行 agent」：agent 在 worker pod 中短时爆发执行，空闲即挂起，之后可在任意可用 worker 上恢复。
- 核心区别在于**解耦**：worker pod 的生命周期与 agent「actor」解耦，actor 由 agent-substrate 的控制面管理，于是 agent 更像按需的 serverless 负载。
- 资源受限的 Kubernetes 集群里，常驻 agent 与频繁启停是两难；agent-substrate 用共享 worker 池换取密度——作者 6 个 AIRE agent 只映射到 6 个 actor 模板，非并发时只需 **1 个** worker pod。
- 并发上升时横向扩容 worker 池（`kagent-default`）即可，不需要为每个 agent 预留专属 pod。
- 结论：安全、身份、隔离、策略控制仍然必需，但「未来不只是安全的 agent，而是可扩展、高效、短暂的 agent」。

## 导读

这是一篇项目对比短文，回答一个很实际的问题：已经有了 Kubernetes 官方的 agent 沙箱方案，为什么还需要另一个运行时项目？作者 Lin Sun 把两者的关注点拆得很清楚——`agent-sandbox` 管安全与生命周期，`agent-substrate` 管密度与效率，二者不是替代关系而是互补。文章顺带交代了她在 Solo.io 把 AIRE agent 迁到 agent-substrate 上的实测结果，以及 kagent 的声明式 YAML 工作流如何配合共享 worker 池。读者能拿到的是一套判断标准：什么时候只上沙箱就够，什么时候必须换运行时模型。

---

Agentic AI 领域跑得极快。不久前我了解到一个很酷的项目 [agent-sandbox](https://github.com/kubernetes-sigs/agent-sandbox)，它复用我们为 Kubernetes pod 已经建好的大量构件（身份、存储、网络）来为 AI agent 提供沙箱环境。

如果你读过那些关于 [AI 编码 agent](https://www.docker.com/blog/ai-coding-agent-horror-stories-security-risks/) 的恐怖故事，或者关注过 OpenClaw、NemoClaw 这类项目，你就知道为 agent 提供安全隔离的环境有多重要。缺少恰当的隔离，agent 会做出你从未打算让它做的事，比如删掉家庭照片或改坏关键文件。

就在几周前的明尼阿波利斯 Open Source Summit North America 上，我和 Bob Killen 在走廊闲聊时了解到一个叫 [agent-substrate](https://github.com/agent-substrate/substrate) 的新项目。立刻吸引我的是它能根据调用动态唤醒 agent，从而在同一份基础设施资源上跑更多 agent，同时仍然享有沙箱执行的安全收益。

自然，我做的第一件事就是和团队讨论怎么把它与 kagent、agentgateway 集成起来。

## 两个项目到底差在哪

### **Agent-sandbox**

agent-sandbox 项目在 Kubernetes [SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps) 旗下，为 Kubernetes 提供 Sandbox 自定义资源（CRD）与控制器。

它主要聚焦于提供：

- 为 agent 提供强身份
- 重启后仍然存在的持久存储
- 沙箱 pod 的生命周期管理
- 通过 Sandbox 控制器实现的安全与隔离

简而言之，agent-sandbox 关注的是让 agent 执行变得安全、可管理、并且是 Kubernetes 原生的。

### **Agent-substrate**

agent-substrate 目前是一个独立项目，不属于任何 Kubernetes SIG 或其他云原生基金会项目，不过未来可能会变。

它构建在 Kubernetes 之上，目标是超越沙箱，聚焦于：

- 更高的规模
- 更好的资源效率
- 更低的执行延迟
- 更动态的 agent 生命周期管理

我的理解是，agent-substrate 提供了以极大规模安全运行 AI agent 所需的运行时构件。

它不再让 agent 作为 pod 持续运行，而是让 agent 在安全的 worker pod 中短时爆发执行，空闲时挂起，之后在任意可用 worker 上恢复。worker pod 的生命周期与 agent「actor」解耦，actor 由 agent-substrate 控制面管理。

在这个模型里，agent 的行为更像按需的 serverless 负载：它们可以被调度、暂停、恢复，开销极小，同时仍然享有基于 Kubernetes 的沙箱隔离（使用 gVisor、Kata Containers 这类轻量运行时）。

下图是两种模型的生命周期差异：

{{< figure src="/images/posts/cncf/1530-why-sandboxing-your-agent-is-not-enough/01-lifecycle.svg"
    caption="左：agent-sandbox 让每个 agent 独占一个常驻 pod，隔离强但空闲时资源仍被预留。右：agent-substrate 把 agent actor 与 worker pod 解耦——调用时短时爆发、空闲即挂起、下次在任意 worker 上恢复，多个 actor 模板共享一个小 worker 池，隔离仍由 gVisor / Kata 保证。" >}}

## 已经有了 agent-sandbox，还需要 agent-substrate 吗？

我认为答案是需要的。

给 agent 做沙箱是必要的，但不充分。

在大多数 Kubernetes 环境里资源是受限的。你必须选择性地决定哪些 agent 常驻。很多 agent 只是偶尔有用，让它们一直开着是浪费。

这就造成一个尴尬的取舍：

- 让 agent 空转，浪费资源
- 或者不停地把它们启停，带来额外开销和延迟

两个选项都不可扩展。

这正是 agent-substrate 有意思的地方。agent-sandbox 关注安全、隔离与生命周期管理，agent-substrate 关注密度、效率与运维可扩展性，同时仍然保留安全的执行模型。

你可以把它理解为：让大规模 agent 舰队变得可行——不仅安全，而且在经济上站得住。

## agent-substrate 与 kagent 的集成

kagent 让我欣赏的一点是它的简洁和基于 YAML 的声明式工作流。你始终知道集群里在跑什么，也能从受版本控制的 manifest 轻松重建环境。

借助 agent-substrate 带来的效率，我们可以用一份共享的 worker 资源池支持多得多的 agent。不再为每个 agent 分配一个专属 pod，而是用共享 worker 池和模板，按需动态执行 agent。

Agent 现在可以随调用出现和消失，同时仍然跑在同一份底层基础设施上。

我已经把自己的 AIRE agent 改成用 agent-substrate 作为运行时。这让我只在需要时调用 agent，而不必让它们一直运行。

它还让多个 AIRE agent（各自具备不同技能，呼应[「别造 agent，去造 skill」](https://www.youtube.com/watch?v=CEvIs9y1uog)这个说法）共享同一个 worker 池，甚至同一个 pod。

结果是更高效的系统：agent 按需可用，空闲资源消耗显著下降，也不再需要频繁地扩缩 pod。

例如，我的六个 AIRE agent 映射到六个 actor 模板，但只要它们不同时运行，就只需要一个 worker pod 来执行。如果并发上升，我只要横向扩容 worker 池（`kagent-default`）就能增加 worker 副本数。

## 最后几点想法

agent-sandbox 与 agent-substrate 解决的是相关但不同的问题。

Agent-sandbox 问的是：*我们如何安全地运行 agent？* Agent-substrate 问的是：*我们如何不仅安全、而且高效地大规模运行 agent？*

随着 AI agent 在 Kubernetes 环境中越来越普遍、而 AI 成本仍是采用过程中最大的顾虑之一，我们需要更有创新性，避免把 agent 的生命周期与 Kubernetes pod 绑得过死。

安全、身份、隔离与策略控制依然必不可少。与此同时，我们需要一种运行时模型，让成百上千个 agent 以休眠状态存在、等待被调用，而不必为了大部分时间闲置的负载准备成百上千个 pod。

未来不只是安全的 agent，而是可扩展、高效、短暂的 agent。

> 💡 **译注**：为什么「把 agent 生命周期绑死在 pod 上」会成为问题？Kubernetes 的调度与资源模型是按「长期占用的副本」设计的：一个 pod 一旦 Running，就会持续向 kubelet 申请 requests/limits（除非使用原地调整或 suspend 之类的特性）。agent 的调用模式却更像函数——每天被调用几十次、每次几十秒。若为每个 agent 常驻一个 pod，实际 CPU 利用率可能只有个位数百分比，而调度器仍按峰值 request 计算容量，导致节点被大量「已预留但闲置」的资源占满。agent-substrate 的做法是把「agent 是什么」（actor 定义 + 模板）与「在哪执行」（worker pod）拆开：worker 池按实际并发伸缩，actor 常驻的是控制面的元数据而不是容器进程，于是密度来自时间复用而非超额分配。

## 延伸资源

- [kagent 与 agent-substrate 上手](https://kagent.dev/docs/kagent/examples/agent-substrate)
- [Christian Posta 对 agent-substrate 的深入解读](https://www.linkedin.com/posts/ceposta_heres-a-deep-dive-on-the-%F0%9D%90%9A%F0%9D%90%A0%F0%9D%90%9E%F0%9D%90%A7%F0%9D%90%AD-share-7470991624601432066-G2Jp/?utm_source=share&utm_medium=member_desktop&rcm=ACoAAABLihcBuozqLyftNtauegAdN2-QszsmqQQ)
- 看 agent-substrate 项目的[路线图](https://github.com/agent-substrate/substrate/blob/main/docs/roadmap.md)

---

## 总结

- **两个项目回答两个不同的问题。** `agent-sandbox` 是安全层：身份、持久存储、隔离、pod 生命周期；`agent-substrate` 是密度层：共享 worker 池、按需唤醒、空闲挂起。把它们当成竞品会选错方向。
- **判断依据是调用模式，不是安全需求。** 如果 agent 需要长时间保持会话状态、或对启动延迟极敏感，常驻沙箱 pod 更直接；如果 agent 是「偶发调用、短时执行」，解耦 actor 与 worker 的收益会非常明显。
- **共享 worker 池的容量按并发买，不按 agent 数量买。** 作者的六个 agent 用一个 worker pod 就够了，只有并发上升才横向扩容——这把成本模型从「agent 数 × 24 小时」改成「峰值并发 × 执行时长」。
- **解耦本身引入了新的关注点。** actor 状态要在挂起与恢复之间可靠持久化（这就回到 agent-sandbox 那套持久存储与身份的能力），worker 池的扩缩策略、隔离边界和冷启动延迟也都需要单独配置。
- **安全与效率不是二选一。** 即便换成 agent-substrate，身份、隔离、策略控制依然必需；变化的是「谁常驻」——常驻的应该是控制面的元数据和模板，而不是容器进程。

