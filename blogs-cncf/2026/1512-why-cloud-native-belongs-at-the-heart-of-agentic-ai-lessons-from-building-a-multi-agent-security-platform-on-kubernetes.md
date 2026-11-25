# 为什么云原生该处在 Agentic AI 的心脏位置：在 Kubernetes 上构建多 Agent 安全平台的五条经验

> 原文标题：Why cloud native belongs at the heart of agentic AI: Lessons from building a multi-agent security platform on Kubernetes
> 原文链接：https://www.cncf.io/blog/2026/06/17/why-cloud-native-belongs-at-the-heart-of-agentic-ai-lessons-from-building-a-multi-agent-security-platform-on-kubernetes/
> 发布日期：2026-06-17
> 原文作者：Willem Berroubache（Orange Innovation 首席安全架构师、CNCF Golden Kubestronaut）

---

## 核心要点

- 每个 agent 都应部署为独立的 Kubernetes Deployment，各自拥有资源限制、身份与重启策略；把所有 agent 塞进一个进程只适合笔记本演示，一个 agent 卡在模型 API 超时上就会拖垮其余所有 agent。
- 不用服务网格也能做 agent 间零信任：cert-manager 签发 per-agent 身份、agent 在 gRPC/HTTP 传输层直接做 mTLS、CiliumNetworkPolicy 限制哪个 agent 身份能访问哪个 MCP server，比上网格更简单。
- 安全约束必须写成 OPA policy + Kyverno admission 规则，而不是塞进 reviewer 的 system prompt——策略可版本化、可单测、可 code review，判定结果确定且可复现。
- A2A 信封里的 `trace_id` 串起整条可观测性：从 trace_id 能拼出完整推理链，把一次内部复盘的耗时从「一天」压缩到「约十五分钟」。
- 用 scikit-learn Isolation Forest 在 17 个特征上以微秒级给每个样本打分，只让少量疑似新型样本进入 LLM 扇出，从而同时压住单事件延迟与 token 成本，让 LLM 层的容量规划变成常规工作。
- Jaeger、cert-manager、Cilium、OPA、Kyverno、Argo CD、Prometheus 这些 CNCF 项目把「agentic AI 当作普通云原生工作负载」变成现实；A2A 与 MCP 同属 Linux Foundation 治理，构成可规划 3–5 年的稳定接口。

## 导读

这篇文章来自 KubeCon + CloudNativeCon Europe 2026 的一场演讲，回答的是会后被反复追问的几个问题：为什么要用云原生跑 agentic AI、哪些 CNCF 项目真正在干重活、人类和团队在环里坐在哪。作者以 Orange Innovation 正在开发的实时安全运营平台为样本，给出五条已经经受住检验的技术经验，并把「人对系统的介入」设计成协议层面的第三种终态而不是事后补丁。读者能拿到的是一套可复用的判断标准：什么时候该用策略而不是 prompt、什么时候该用经典模型给 LLM 设闸门、什么时候该把 agent 当成普通微服务而不是特例。

---

今年 3 月，我在阿姆斯特丹的 KubeCon + CloudNativeCon Europe 2026 上做了一场演讲。会后，同样的问题在 CNCF Slack 上和线下反复被提起：为什么非要把 agentic AI 建在云原生基础之上？到底哪些 CNCF 项目在承担真正的重活？人坐在哪个位置，团队又该怎么围绕它组织？下面是简短的回答，来自我们正在 Orange Innovation 开发并逐步推广的一套系统。

先交代背景：这是一套保护受监管生产环境的内部实时安全运营平台，目前处于活跃开发阶段，推广正在进行中。agent 之间的协调用 A2A 协议（2025 年开源，现由 Linux Foundation 治理）。环境集成用 MCP（托管在 Linux Foundation 旗下的 Agentic AI Foundation）。Falco 借助 eBPF 拦截我们所监控工作负载上的每一次系统调用；事件经 Kafka 流入一个经典的 Isolation Forest 异常模型，由它在 LLM 驱动的 agents 前面做预筛。目标很明确：实质性地缩短平均检测与响应时间，并把规则编写的负担从人类分析师转移到 agent 层。下面的经验是为这个场景写的，但同样适用于任何由 SOC 团队和平台团队共同为生产环境负责的云原生资产。

{{< figure src="/images/posts/cncf/1512-why-cloud-native-belongs-at-the-heart-of-agentic-ai-lessons-from-building-a-multi-agent-security-platform-on-kubernetes/01-overview.svg"
    caption="系统总览（改编自作者在 KubeCon + CloudNativeCon Europe 2026 的演讲）：Kafka 承载 Falco 事件，Isolation Forest 预筛后交给 Coordinator，Coordinator 通过 A2A 编排 Detect（Falco + ML）、Analyse（威胁分析师）、Remediate、Notify（Mattermost）四个专职 agent，另有 Human-in-the-Loop 分支与一条重训异常模型的反馈回路。" >}}

下面是五条到目前为止站得住的技术经验，然后是我们在团队与社区之间怎么分工，最后收一句：为什么 CNCF 与 Linux Foundation 的技术栈是这类系统的正确基底。

## 1. 每个 agent 都是一个 Kubernetes 工作负载，而不是进程内模块

我们把每个 agent 部署成独立的 Deployment，各自拥有资源限制、身份和重启策略。大多数 agent 内部用 LangGraph 跑它们的工具调用与推理循环；少数几个为了更紧的控制而完全手写、不引入框架（见下文「为什么是这套技术栈」）。agent 层的行为和任何微服务网格一样：金丝雀发布、HPA、namespace 隔离都可以直接套用，不需要发明新东西。相反的做法——所有 agent 跑在一个进程里——在笔记本上演示更快，但在生产环境一定是错的。一个 agent 卡在模型 API 超时上，会把其余所有 agent 一起拖下水。

## 2. Agent 间流量需要 mTLS，而不是服务网格

A2A 消息里携带的是检测规则提案和响应动作，按威胁模型来看，它们的敏感程度至少不亚于数据面。

我们没有跑服务网格。**cert-manager** 为每个 agent 签发身份；agent 在自己的 gRPC/HTTP 传输层直接做 mTLS，没有 sidecar。**Cilium** 提供网络底座，**CiliumNetworkPolicy** 限制哪些 agent 身份可以访问哪个 MCP server。这三者的组合（cert-manager + agent 级 mTLS + CiliumNetworkPolicy）比上一个网格简单得多，却能拿到网格本来能给我们的东西。

在所有选择里，A2A 是我会毫不犹豫再做一次的那个。它 2025 年开源、由 Linux Foundation 治理，不绑定任何单一框架，因此运营方可以围绕它规划一个 3 到 5 年的部署。把 A2A（LF）与 CNCF 技术栈（LF）配在一起，意味着整个基底都落在同一把开放治理的伞下——在受监管行业，这既是技术论证，也是采购论证。

> 💡 **译注**：这里的取舍值得说清楚「为什么」。服务网格解决的是「流量怎么走、能不能走」，而 agent 间通信真正要证明的是「这条消息是谁发的、他代表谁、他有权提这个动作吗」。把 mTLS 直接做在 agent 自己的传输层，证书与 agent 身份一一对应，鉴权链路短、故障域小；服务网格的 sidecar 会多一层要排查的转发与配置，而它擅长的大规模流量治理在这个场景里收益有限。这也是为什么后面的 OPA 策略与这里的身份方案是配套的：身份先确定「是谁」，策略再判定「能不能」。

## 3. Agent 的安全约束是策略即代码，不是 LLM 的 prompt 推理

在我们的架构里，由一个 reviewer agent 判定某个待执行动作是否安全。这个动作可能是下发一条检测规则、执行一次隔离、改动一条防火墙规则。直觉做法是把安全约束写进 reviewer 的 system prompt。不要这么做。

在 reviewer 的上游，威胁分析师 agent 会按 MITRE ATT&CK 框架对每次升级做分类，这样 reviewer 拿到的是结构化输入，而不是自由形式的 LLM 散文。我们把 reviewer 的约束编码成 OPA 策略和 Kyverno admission 规则。reviewer 通过 MCP 调用 OPA，拿到一个确定性的裁决，然后执行。reviewer 自己的 prompt 很短，说实话也很无聊。而策略是版本受控的、有单测的、像任何其他产物一样经过 code review 的。如果只能先改一件事，就改这件。

> 💡 **译注**：为什么不把约束放进 prompt？因为 prompt 里的约束是「概率性服从」的：模型可能被越权指令带偏、可能因为上下文变长而遗忘前面的约束、也可能在同一个输入上给出不同判定。而安全动作要的是「同一个输入永远同一个结论」，并且这个结论要能被审计、能被 diff、能被回滚。把判定挪到 OPA，等于把「模型觉得可以」换成「策略允许」，代价是要多维护一层策略代码，收益是这条链路可以被验证。

## 4. 可观测性搭在 A2A 的 trace_id 上，配置归 GitOps

A2A 信封为每个任务携带一个 trace_id；正是这个 trace_id 把我们的可观测性串在一起。agent 输出结构化 JSON 日志，里面带 trace_id、agent 身份、发起过的 MCP 调用以及 LLM 的 token 用量。**Prometheus** 抓取每个 agent 的指标（请求速率、MCP 调用延迟、reviewer 的自动执行 / 自动拒绝 / 升级比例）。当问题变成「到底是不是正确的那个 Pod 访问了正确的那个服务」时，**Cilium Hubble** 提供流量视图。

开发期间第一次给内部干系人完整讲解某个自动决策时，我们把那个 trace_id 下的所有条目拉出来排在一起。整条推理链大约十五分钟就走完了。如果没有 trace_id 在 A2A 上的传播，这大概要花一天。

每个 agent 的 system prompt、工具列表和输出 schema 都是 Kubernetes 自定义资源，由 **Argo CD** 从 Git 中 reconcile。reviewer 的策略包放在同一个仓库里。推动一次变更就是一个 pull request：经过 code review、留痕、可回滚。多数早期多 agent 部署恰恰栽在这里：prompt 散落在 notebook 和配置文件里，直到某一天某个 agent 给了大家一个「惊喜」。

## 5. 用经典异常模型给 LLM 做闸门

如果每个事件都触发完整的 agent 扇出，LLM 层会主宰整个平台的成本结构。我们把一个 scikit-learn 的 Isolation Forest 放在 agent 前面，在 17 个特征上以微秒级给每个样本打分；只有超过标定阈值的样本才会进入 agent 扇出。LLM 只在那一小部分看起来确实新颖的样本上被调用——而这恰好就是人类检测工程师过去在做的那一小片工作。单事件延迟和 token 成本因此都有上界，给 LLM 层做容量规划也就变成了常规工作。

Isolation Forest 按设计每周重训一次，而特征分布漂移本身就是一条会触发告警的 Prometheus 指标。异常阈值不是静态常量，它是 reviewer 在决策时查询的一个策略参数。我们可以在负载高的时候把它收紧，而不需要重新部署 agent。

## 把人类留在环内，靠协议而不是靠文化

每个有后果的决策都有三种终态：自动执行、自动拒绝，或者升级到 Mattermost 上的 SOC 分析师——附带完整推理链，以及可以直接在对话里批准、驳回或深入调查的 ChatOps 命令。第三种不是错误路径，它是 reviewer 的一种正常输出。它被设计成在三种情况下触发：reviewer 置信度低于阈值；资产位于「始终升级」名单上（控制面组件、身份存储，以及任何面向客户或合规敏感的资产）；或者提议的动作会超出配置好的爆炸半径。

「这个案例该不该升级」是一个确定性的策略裁决，在 Git 里版本控制，有自己的 SLO 和仪表盘。它不是「今天哪位分析师值班」的问题。如果你的 HITL 方案是「以后再补一个审批步骤」，或者「分析师随时可以介入」，那你还谈不上有 HITL。

下图是从异常样本到三种终态的判定路径，注意策略判定被夹在 LLM 之前和之后各一次：

{{< figure src="/images/posts/cncf/1512-why-cloud-native-belongs-at-the-heart-of-agentic-ai-lessons-from-building-a-multi-agent-security-platform-on-kubernetes/02-decision-path.svg"
    caption="判定路径：Isolation Forest 先把海量事件压成少量疑似新型样本，威胁分析师给出 MITRE ATT&CK 分类，reviewer 通过 MCP 调用 OPA 拿到确定性裁决，最终落到自动执行、自动拒绝或按常驻升级规则升级给 SOC 分析师。" >}}

## 开发到推广实际是怎么走的

随着我们从开发转入推广，运维模型已经长得像我们跑过的任何一个 Kubernetes 平台。告警是结构性的：策略包 admission 失败、MCP server p99 延迟、异常预筛漂移、A2A 队列深度超过水位线。而不是「agent X 给了一个奇怪的回答」。当某个 agent 在迭代中退化，我们把它当作普通的生产微服务退化来处理：通过 Argo CD 回滚自定义资源、开一张工单、通过 GitOps 交付修复。不需要发明专属的 agent 事故手册——而这正是重点。

对 SOC 团队来说，变化的是工作的性质。规则编写多年来一直是结构性瓶颈，把它转移给 agent 层是明确的目标。工程师将转为维护 reviewer 的安全策略，并对已部署的规则做抽查审计，而不是亲手写规则。日常打交道的产物（CRD、策略、GitOps pull request）本来就是 SOC 与平台团队一起处理惯了的。

## 跨团队与社区的工作如何组织

没有拉通的团队，这一切都不成立。每周有三个组会碰这套系统：SOC，负责检测结果与 reviewer 的安全策略；平台团队，负责集群、GitOps 流水线与 agent 运行时；以及一个小规模的 AI 工程组，负责 agent 契约与异常模型。我们刻意把三者之间的契约保持得又窄又可机器读取（CRD、OPA bundle、A2A schema），这样某个区域的变更永远不依赖于另一个区域开一次会。

我们要的运营收益不只是速度，而是容量。扩展检测覆盖范围过去意味着多招分析师来写更多规则；有了 agent 层，它意味着多部署几个 agent 副本、把 reviewer 的策略包收紧——对一个受人力束缚的问题而言，这是一个有意义的杠杆，同时把时间还给了分析师，让他们专注在真正需要人的案件上。

对外，这套系统也存在于一个社区里。CNCF Landscape 以及挂在它上面的成熟度信号（Sandbox、Incubating、Graduated，加上采用情况与治理数据）实实在在地塑造着我们的技术选择：在评估网络策略执行、身份签发或异常检测工具时，Landscape 给了我们一个厂商中立的起点，而项目成熟度告诉我们，在受监管的生产环境里可以负责任地运行什么。同一副眼镜也决定了我们往哪里回馈。我们跟踪 A2A 与 MCP 仓库里的 upstream issue，把我们撞到的问题报上去，把经验喂回 CNCF 工作组。KubeCon 演讲和 CNCF Slack 上的讨论串是这条回路的一部分，而不是事后补充。选择云原生与 LF 治理的协议，意味着改进这个基底的不只有我们一家。

## 为什么是这套技术栈

如果上面这些在纸面上看起来还算可行，那只是因为我们所构建其上的 CNCF 与更广泛的 Linux Foundation 项目确实够好。它们让我们能把 agentic AI 当作一种普通的云原生工作负载，而不是特例。Kubernetes 让部署以最好的方式变得无聊。Falco 给了我们一个不需要自己写的、系统调用级别的检测底座。Cilium 和 Hubble 认真对待身份感知的网络策略。cert-manager 把 per-agent mTLS 变成一项配置。OPA 和 Kyverno 让策略即代码成为默认选项。Argo CD 让「为 agent CRD 做 GitOps」变成一天就能完成的事。Prometheus 是云原生世界赖以运行的指标层。

在 agentic AI 这一侧，AAIF 给了 MCP 一个中立的家，A2A 则在 Linux Foundation 下治理。LangGraph 是我们试过若干替代方案之后定下来的 agent 运行时，但它不是唯一的路：CrewAI、AutoGen、LlamaIndex 这类框架处在同一空间里，而对于某些 agent，当我们需要对状态机、重试语义和工具调用顺序有完全控制时，我们会刻意保持逻辑手写、不引入任何框架。我们把协议（A2A、MCP）当作持久接口，把运行时当作可以重新审视的选择。

我被问得最多的两个问题是：agentic AI 到底为什么要用云原生，以及人和团队在环里坐在哪。Agentic AI 继承了云原生已经解决过的所有运维问题（身份、隔离、策略、可观测性、GitOps），另造一套并行基底是白费力气。而人的路径与团队契约必须是系统的正常输出，而不是事后拧上去的例外。欢迎在 CNCF Slack 上找我，或者在 KubeCon 上聊。

## 关于作者

[Willem Berroubache](https://www.linkedin.com/in/willem-b/) 是 Orange Innovation 的首席安全架构师，负责 Orange 5G 核心网的云原生安全架构。他是 CNCF Golden Kubestronaut，并于 2026 年入选 Orange 安全专家组的成员。他曾在 KubeCon + CloudNativeCon Europe 2026 [阿姆斯特丹站](https://www.youtube.com/watch?v=XiNsfhUxO2Y)演讲。

---

## 总结

**1. 把 agent 当微服务，而不是当一种新物种。**独立 Deployment、独立资源限制与身份、金丝雀发布、HPA、namespace 隔离——这些手段在 agent 上全都适用。反过来说，凡是必须「发明一套新运维体系」的方案，多半是把本可以复用的东西重造了一遍。

**2. 身份与策略是两件事，各有各的实现位置。**身份用 cert-manager + 传输层 mTLS + CiliumNetworkPolicy 解决「谁在跟谁说话」；策略用 OPA + Kyverno 解决「这个动作允不允许」。把后者塞进 prompt，等于把确定性判定降级成概率性服从。

**3. 可观测性的抓手是一个 ID，不是一堆仪表盘。**A2A 的 trace_id 贯穿 agent 身份、MCP 调用、token 用量与流量视图，让一次自动决策可以被完整复盘。没有这个 ID，多 agent 系统出问题时你只能靠猜。

**4. 成本要在大模型之前拦，不能在大模型之后省。**Isolation Forest 用微秒级打分把 99% 的无聊事件挡在 LLM 之外，把 LLM 调用量压到「确实新颖」的那一小片。这既是成本策略，也是延迟策略，还顺带让容量规划回归常规。

**5. HITL 是第三种终态，不是一个兜底按钮。**升级条件写成策略、写进 Git、配 SLO 与仪表盘，「谁值班」就不影响结果。用「以后再加审批」当 HITL 的方案，在第一次事故里就会暴露。

**6. 选 LF 治理的协议是为未来三年买保险。**A2A 与 MCP 不绑定框架、不受单一厂商控制，因此可以作为长期接口；运行时（LangGraph 也好、手写也好）是可以换的实现细节。在受监管行业，这一条同时是技术论证与采购论证。

一句话概括：**agentic AI 并没有带来新的运维问题，它带来的是把身份、策略、可观测性与 GitOps 一次性做对的压力——而这四件事云原生已经解决了。**
