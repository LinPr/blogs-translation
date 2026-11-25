# Kubescape 4.0 发布：企业级稳定性遇上 AI 时代

> 原文标题：Announcing Kubescape 4.0 Enterprise Stability Meets the AI Era
> 原文链接：https://www.cncf.io/blog/2026/03/26/announcing-kubescape-4-0-enterprise-stability-meets-the-ai-era/
> 发布日期：2026-03-26
> 原文作者：Ben Hirschberg（Kubescape Core Maintainer，ARMO CTO）

---

## 核心要点

- **运行时威胁检测**与 **Kubescape Storage** 双双达到 GA，检测规则基于 CEL，并且可以直接访问作为工作负载安全基线的 Application Profiles。
- 规则与 RuleBindings 改为 Kubernetes CRD 管理，告警可导出到 AlertManager、SIEM、Syslog、Stdout 与 HTTP webhook。
- 移除 host-sensor，并把 host-agent 的能力合并进 node-agent，消除了「弹出式高权限 Pod」与「两个 Agent 要管」的问题。
- AI 双向布局：一是通过 KAgent 原生插件让 AI 助手读取集群安全状态，二是针对 [KAgent](https://kagent.dev/) 本身做安全态势扫描——覆盖其 CRD 上 **42 个**安全关键配置点，推出 **15 条** Rego 控制。
- 合规方面新增 CIS Benchmark **1.12**（Vanilla Kubernetes）与 **1.8**（EKS、AKS）支持。

## 导读

Kubescape 4.0 的发布重点不是「又加了多少检测规则」，而是把之前处于试验状态的两块基础设施——运行时威胁检测与专用存储层——推到了 GA。同时它做了一次不小的架构清理：去掉 host-sensor、合并 host-agent，让集群里只剩下一个需要管理的 Agent。最后一块是新意所在：它同时从「让 AI 用 Kubescape」和「用 Kubescape 保护 AI」两个方向切进 AI 时代。下面按这四条线展开。

---

我们很高兴地宣布 Kubescape 4.0 发布。这是一个里程碑版本，为开源 Kubernetes 安全带来了企业级稳定性与先进的威胁检测能力。这一版聚焦于让安全更加主动、更具可扩展性。它还引入了新能力：一方面让 AI Agent 能够利用 Kubescape 扫描集群，另一方面也能对 AI Agent 本身做安全态势扫描。

### 运行时威胁检测正式 GA

本次发布的最大亮点是运行时威胁检测（Runtime Threat Detection）正式 GA。经过严格测试，我们已在规模化场景中验证了其稳定性。

该引擎由基于 CEL 的检测规则驱动。这些 Common Expression Language 规则效率很高，并且可以直接访问 Kubescape Application Profiles——后者是工作负载的安全基线。

*来源：Kubescape.io*

Kubescape 4.0 监控的事件覆盖面很广，包括：

- **系统交互**：进程、Linux capabilities 与系统调用
- **连通性**：网络与 HTTP 事件
- **存储**：文件系统活动

为便于运维，规则（Rules）与 RuleBindings 现在以 Kubernetes CRD 的形式管理。你可以把告警导出到既有技术栈，包括 AlertManager、SIEM、Syslog、Stdout 与 HTTP webhook。

更多信息请查阅 [Kubescape 文档](https://kubescape.io/docs/operator/runtime-threat-detection/)。

> 💡 **译注**：为什么「规则是 CEL、且能直接读 Application Profiles」这件事重要？传统运行时安全工具往往自带一套私有规则 DSL，基线（什么算正常行为）与检测（什么算异常）分属两个系统，规则写起来要跨库关联。这里 Application Profiles 记录的是工作负载「实际跑起来长什么样」——执行了哪些进程、读了哪些文件、连了哪些地址；CEL 表达式则可以在同一次求值里既引用事件字段又引用基线 Profile。结果是检测规则从「写死的黑名单」变成「相对基线的偏离判断」，误报率与维护成本都随之下降。

### Kubescape Storage 正式 GA

Kubescape Storage 已正式 GA。这个组件利用 [Kubernetes Aggregated API](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/apiserver-aggregation/)——一项 Kubernetes 原生特性——充当所有安全元数据的集中式仓库。

通过把 Application Profiles、SBOM 与漏洞清单等自定义对象迁移到这个专用存储层，我们确保安全数据不会压垮标准的 etcd 实例。该架构已被证明能够承受大规模、高密度集群的需求，提供现代企业环境所需的性能。

更多信息，可参考 [Amir Malka](https://docs.google.com/document/d/1kPhlOkrkaK8n84a_HCttvFVJNPHUVLdu7FuGm-BIrpw/edit?tab=t.0#bookmark=id.tmozph365zie) 在 KubeCon + CloudNativeCon North America 2025 的分享：
[Extending Kubernetes API: The Hidden Power of Aggregated Server Objects – Amir Malka, ARMO](https://www.youtube.com/watch?v=ifwNDvRSQWU)

### 增强的 node-agent 与 host-sensor 的移除

基于社区关于节点扫描复杂度的反馈，我们在 Kubescape 4.0 中移除了 host-sensor。这种「弹出式」DaemonSet 方案虽然有效，但常被认为侵入性强，且从安全视角难以监控。

我们也正式移除了 host-agent，并将其能力直接整合进 node-agent。通过在 Kubescape 核心微服务与 node-agent 之间建立直连 API，我们不再需要临时性的高权限 Pod。这一架构调整让你可以维持更干净的集群环境，只需管理一个 Agent，使安全态势更稳定、更易审计。

下图示意这一架构变化前后，Agent 与集群交互方式的差异：

{{< figure src="/images/posts/cncf/1454-announcing-kubescape-4-0-enterprise-stability-meets-the-ai-era/01-agent-consolidation.svg"
    caption="4.0 之前：host-sensor 以临时高权限 DaemonSet 弹出、host-agent 与 node-agent 并存；4.0 之后：能力收敛到单一 node-agent，核心微服务通过直连 API 访问它。" >}}

### Kubescape 进入 AI 时代

随 Kubescape 4.0 的发布，我们从两个同等重要的视角切入 AI 原生时代的独特挑战。这一聚焦很关键：那些支撑现代基础设施扩展的云原生原则，同样是下一代推理流水线与智能 Agent 系统的基础。我们喜欢把这称为「AI 安全硬币的两面」：用 Kubescape 为 AI Agent 赋予网络安全能力，以及用 Kubescape 保护这些 Agent 本身。

#### 为 AI 安全助手赋能

随着 AI 推理成为下一类主要云原生工作负载、Kubernetes 演化为智能系统的平台，Kubescape 4.0 引入了 KAgent 原生插件，让 AI 助手可以直接从集群中分析 Kubernetes 安全态势。该插件为 AI Agent 提供以下能力：

- **安全扫描**：AI Agent 可以列出并检查漏洞清单中的 CVE，审阅配置扫描结果以识别 RBAC 问题或缺失的 security context。
- **详细修复建议**：Agent 可以获取修复漏洞的具体指引。
- **运行时可观测性**：借助 ApplicationProfiles 与 NetworkNeighborhoods，AI 助手可以查看容器在真实运行中的行为，例如发起了哪些系统调用、访问了哪些文件、如何在网络上通信。

这一集成让 AI Agent 成为真正的安全助手，协助人来解读复杂的安全状态并做出有依据的决策。

#### 扫描 AI 自身的态势

AI Agent 正在获得更多自主权，这意味着它们的基础设施必须被保护起来。我们需要健壮的安全护栏，阻止 Agent 利用这些基础设施执行高风险动作，例如未授权访问或删除生产数据。Kubescape 4.0 针对 [KAgent](https://kagent.dev/)——用于 AI 编排的 CNCF Sandbox 项目——引入了专门的安全态势扫描。

由于 KAgent 在 AI 模型与企业基础设施之间建立了直接通路，配置错误可能带来高风险。我们的新分析在 KAgent 的 CRD 中识别出 42 个安全关键配置点。我们推出了 15 条基于 Rego 的控制，用于检测以下问题：

- 默认 Deployment 中空的 security context
- 缺失的 NetworkPolicy
- 控制器级命名空间监听权限过大

通过应用这些严格标准，我们确保你 AI 运营的「大脑」与它们所管理的工作负载一样安全。

### 合规

在不断演进的云原生图景中，健壮的治理与一致、可审计的合规是支撑安全且可持续创新的关键基础。Kubescape 持续帮助你让集群符合最新的行业标准：

- **CIS Benchmark 更新**：支持 **1.12**（Vanilla Kubernetes）与 **1.8**（EKS、AKS）版本。

**社区一角**

我们欢迎新任维护者 Amir Malka，并感谢荣誉维护者 David Wertenteil 与 Craig Box 多年来的贡献。

如需加入 Kubescape 社区、了解如何提问、参与讨论与贡献，请访问[这里](https://github.com/kubescape/project-governance/blob/main/COMMUNITY.md)。

如果你是 Kubescape 用户，我们很想听到你的声音。如果你愿意向社区分享有趣的用例，或希望把自己加入[采用者名单](https://github.com/kubescape/project-governance/blob/main/ADOPTERS.md)，请联系我们。

---

## 总结

- **本次发布的主线是「把试验能力扶正」而非「加功能」**：运行时威胁检测与专用存储层同时 GA，意味着可以按生产标准做容量规划与 SLA 评估。
- **单一 node-agent 是一次实打实的运维简化**：从「弹出式高权限 DaemonSet + 双 Agent」收敛到一个常驻 Agent，影响的是集群准入权限面与审计路径，不只是组件数量。
- **CEL 规则 + Application Profiles 的组合改变了检测范式**：检测从静态黑名单变为相对基线的偏离判断，基线与规则同处一套可被规则直接引用的模型里。
- **AI 安全的「两面」要分开验收**：KAgent 插件解决的是让 Agent 读懂安全状态，KAgent 态势扫描解决的是 Agent 自身配置是否安全（42 个配置点、15 条 Rego 控制），两者的失效模式完全不同。
- **Aggregated API 撑住存储层，但代价是引入了额外 apiserver**：把 SBOM、漏洞清单等大对象从 etcd 挪走的收益明确，可用性与升级路径需要按扩展 apiserver 的运维模型来规划。
