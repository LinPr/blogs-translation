# 欢迎 OpenShell 加入 CNCF：用开放治理来保障 Agentic AI

> 原文标题：Welcoming OpenShell to the CNCF: Open Governance to Secure Agentic AI
> 原文链接：https://www.cncf.io/blog/2026/11/10/welcoming-openshell-to-the-cncf-open-governance-to-secure-agentic-ai/
> 发布日期：2026-11-10
> 原文作者：Jonathan Bryce（CNCF）、Ali Golshan（NVIDIA）

---

## 核心要点

- CNCF 在 KubeCon + CloudNativeCon North America 上接受 OpenShell 为 Sandbox 项目；该项目由 NVIDIA 捐献给基金会，定位是「保障与治理自主 AI agent 的开源运行时」。
- 核心主张是**执行点必须在 agent 之外**：要在 agent 所运行的基础设施里强制执行策略，而不是指望 agent 自己守规矩——因为 agent 需要真实能力，但不能有不受约束的数据、密钥和网络访问。
- OpenShell 采用 Cedar（另一个 CNCF 项目）作为策略语言，是「CNCF 项目互相搭台」的实例；从立项起就有 NVIDIA、Red Hat、Docker、Canonical 的核心贡献者。
- 治理上已经对齐基金会标准：采用 CNCF Code of Conduct、公开 RFC 流程、明确的厂商中立承诺，项目仓库从 NVIDIA 迁到中立组织 `ai-openshell`。
- 设计上靠扩展点适配异构环境——provider、compute、治理与审批流、策略执行、隔离、凭据管理都可以替换，团队能渐进采用并接上既有设施。
- 最需要社区投入的方向很具体：可观测性（与 OpenTelemetry 对齐的 metrics、traces、audit events）、跨 Linux/macOS/Kubernetes 的隔离、打包与发布工程（可复现构建、SBOM、签名），这些也直接服务于未来晋级 Incubation 的要求。

## 导读

这是一篇项目接纳公告，但信息密度集中在「为什么这个层级必须中立」上。文章先给出问题陈述：组织要给 agent 真实能力，又不能给它无约束的访问权，而这类强制只能落在 agent 之外的基础设施里。接着解释 OpenShell 为何适合放到基金会——多家厂商从第一天就参与核心开发，且已有 RFC 流程与厂商中立承诺。第三段讲扩展点设计如何应对「没有两家组织用同样方式跑 agent」，最后列出具体的参与方向。读完后你会清楚 OpenShell 在技术栈中的位置（agent 运行时之下的治理层），以及它与 Cedar、OpenTelemetry 的接缝在哪。

---

今天在 KubeCon + CloudNativeCon North America 上，云原生计算基金会（CNCF）欢迎 OpenShell 成为 Sandbox 项目。NVIDIA 把 OpenShell——一个用于保障与治理自主 AI agent 的开源运行时——捐献给了基金会这个由社区主导的家。

当组织让 AI agent 真正开始干活，它们需要给 agent 真实的能力，同时又不能给它们对数据、密钥或网络的不受约束的访问权。这要求在 agent 之外、就在 agent 所运行的基础设施之内执行强制。

OpenShell 做的正是这件事：它管理与监控 agent 的行为，为它能做什么提供并强制执行基于策略的边界。OpenShell 采用 Cedar——另一个 CNCF 项目——作为其策略语言。这是 CNCF 项目彼此构建的一个很好的例子。

> 💡 **译注**：为什么强调「在 agent 之外执行」？因为 agent 的决策是非确定性的，任何写进 prompt 或 agent 代码里的限制，本质上都只是建议——模型可以在某一次推理里不遵守，也可能被注入的输入绕过。而基础设施层的策略引擎不参与推理，它只看请求的对象和动作，判定结果是确定的。这也是 OpenShell 借用 Cedar 的原因：策略要能被机器机械地求值，而不是被「理解」。

**为什么它属于云原生社区**

agent 正在成为云原生基础设施的一部分，而治理它们的那一层应当是共享的、厂商中立的，并对所有依赖它的人开放。OpenShell 已经体现了这种精神。来自 NVIDIA、Red Hat、Docker 和 Canonical 的核心贡献者从项目创立之初就参与其中。他们的早期参与，加上许多其他采用 OpenShell 的组织，显示出行业对「agentic 系统需要可靠控制」这一点有广泛共识。

> "开源是企业信任的基础。当 agent 成为云原生基础设施的一部分，围绕它们的控制必须是开放的、可审计的，并与生态共同构建。把 OpenShell 带到 CNCF，就是把项目的治理交到社区手中。Red Hat 一直相信创新在开放协作中生长，我们很高兴能与 NVIDIA 及更广泛的生态一起，帮助推进 OpenShell。"
>
> —— Chris Wright，Red Hat 首席技术官、全球工程高级副总裁

把 OpenShell 作为中立基金会项目捐给 CNCF，是扩展与壮大 OpenShell 项目的自然下一步。它已采用 CNCF 行为准则，运行公开的 RFC 流程，并遵循一套包含明确厂商中立承诺的治理模型。通过与来自业界各处的伙伴和 maintainer 一同贡献 OpenShell，NVIDIA 希望让安全的 AI 惠及所有人——用的正是支撑其他 CNCF 项目的那套开放治理模型。

**为生态而设计**

没有两家组织以同样的方式运行 agent。它们使用不同的基础设施、密钥存储、推理服务提供方和治理实践，而且这些选择会随时间改变。OpenShell 通过定义良好的扩展点来适配这种多样性，覆盖 provider、compute、治理与审批工作流、策略执行、隔离以及凭据管理。团队可以渐进式采用，并把已有在用的组件替换进来。它也为厂商、集成商和终端用户提供了明确的参与位置。

**变与不变**

OpenShell 正从 NVIDIA 的 GitHub 仓库迁移到中立组织 `ai-openshell`。围绕集成组件和横切主题（例如可观测性）将成立工作组和特别兴趣小组（SIG）。

NVIDIA 的核心工程工作会继续，同时我们欢迎其他感兴趣的各方贡献。

**参与方式**

无论你的组织已经在用 OpenShell，还是刚开始了解它，贡献都是塑造它未来的最好方式。特别欢迎以下方向：

- **扩展实现。** 为 compute、凭据管理、推理和日志提供参考实现，以及共享文档与一致性测试，使第三方集成行为保持一致。
- **策略与治理模式。** 真实世界的审批流、egress 规则和按租户的策略，以示例或策略库的形式共享，并对基于 Cedar 的策略方案给出反馈。
- **隔离与平台覆盖。** 扩展对 Linux、macOS 和 Kubernetes 的支持，安全评审、对抗性测试，以及厂商中立的机密计算工作。
- **可观测性。** 与 OpenTelemetry 对齐的一致 metrics、traces 和审计事件。
- **打包与发布工程。** 包维护、可复现构建、SBOM、签名和 CI——这些也都服务于 Incubation 的要求。
- **规模化部署。** 多租户、身份与访问集成，以及来自你们自身部署实践的策略管理工作流。

**加入进来**

- 加入[社区邮件列表](https://groups.google.com/a/ai-openshell.org/g/openshell-community/about)，获取会议纪要与会议邀请。
- 在 CNCF Slack 频道 [#openshell-dev](https://slack.cncf.io/) 找到项目。
- 关注 [ai-openshell GitHub 组织](https://github.com/ai-openshell)，查看新仓库、"good first issue" 标签和设计提案。

贡献者、终端用户，以及两者兼是的人，都欢迎。我们期待与你一起构建开放 agent 治理的未来。

---

## 总结

- **位置**：OpenShell 不是 agent 框架，而是 agent 所运行的基础设施里的治理与强制层——它管行为、管边界，不管如何编排提示或工具。
- **为什么必须在 agent 之外**：agent 的推理是概率性的，写在其中的约束只是建议；策略引擎只对「对象 + 动作」做确定判定，不受模型状态影响。
- **关键依赖**：策略语言选 Cedar（同为 CNCF 项目），可观测性方向对齐 OpenTelemetry——这两处是最值得关注的生态接缝。
- **治理先行**：采用 CNCF 行为准则、公开 RFC、厂商中立承诺，仓库迁入 `ai-openshell`，并已有多家厂商的核心贡献者，这是它相较单一厂商 agent 安全方案的主要区别。
- **适配异构**：通过 provider、compute、审批流、策略执行、隔离、凭据管理六个扩展点，允许渐进采用而非整体替换。
- **注意边界**：这是 Sandbox 项目，公告并未给出性能或安全认证类数据；文中列出的隔离、打包、可观测性等方向属于**待做**的社区工作，不是既成能力。
