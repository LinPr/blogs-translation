# 在 Falco 中管理威胁情报

> 原文标题：Managing threat intelligence in Falco
> 原文链接：https://www.cncf.io/blog/2024/11/12/managing-threat-intelligence-in-falco/
> 发布日期：2024-11-12

---

## 核心要点

- Falco 以 eBPF 监控系统调用与审计事件，但规则与威胁情报的**生命周期管理**才是生产落地的真正难点。
- **Falcosidekick** 负责外发：把 Falco 事件扇出到 Slack、Elasticsearch、Prometheus、SIEM，支持工作流与 FaaS 自动响应。
- **Falco Talon** 负责处置：基于「正常行为」基线触发动作，例如优雅终止工作负载、NetworkPolicy 隔离 Pod、追加日志。
- **falcoctl** 负责规则供给：通过 OCI registry 安装、升级、降级规则与插件，误报时可快速回滚。
- 行为基线 + Talon 的方案对规则更新频率要求低，适合 PCI DSS、SOC 2 这类强合规场景，但前提是摸清系统的正常行为。
- 托管 Falco Feeds 用来持续跟进新威胁（如 SCARLETEEL、CRYSTALRAY）与合规框架（PCI DSS、SOC2、FedRAMP、NIS2、GDPR）的规则集。

## 导读

作者 Nigel Douglas（Sysdig）在 CNCF 博客上回答了一个很具体的问题：Falco 装好之后，规则、告警和误报该怎么长期管下去。文章没有泛泛介绍 Falco 的检测原理，而是把生态里的三个工具拆开讲清楚各自的位置——Falcosidekick 管外发、Falco Talon 管处置、falcoctl 管规则版本。三者可以单用也可以串起来用，选哪种取决于团队更愿意维护「已知威胁的签名」还是「正常行为的基线」。文末还附了 2024 年 Falco 社区调研的入口。

---

Falco 已成为安全从业者保护容器化与云原生环境的重要工具。借助 eBPF（Extended Berkeley Packet Filter）的能力，[Falco](https://falco.org/) 监控系统调用与审计事件，从而检测主机和容器中的恶意行为，无论基础设施规模多大。除了核心检测能力，Falco 还与行业标准框架提供了关键集成，例如 [**MITRE ATT&CK**](https://falco.org/about/use-cases/#threat-detection) 与 [**PCI DSS**](https://falco.org/blog/falco-pci-controls/)，用于落实监管合规与安全标准。

随着这个 [**CNCF 毕业项目**](https://www.cncf.io/announcements/2024/02/29/cloud-native-computing-foundation-announces-falco-graduation/)不断演进以适配行业需求，从业者面临的最紧迫挑战之一，是让自己这套 Falco 实例始终跑在演进的威胁与监管要求前面。面对规则管理与更新的复杂性、误报的处理、以及跟踪新出现的威胁，安全团队该如何高效地用 Falco 管理威胁情报？本文会探讨若干工具与方法，帮助管理 Falco 的规则并扩展其能力，以应对现代网络安全挑战。

### Falcosidekick

[**Falcosidekick**](https://github.com/falcosecurity/falcosidekick) 是一个轻量方案，通过把 Falco 事件数据转发到各种第三方服务来扩展 Falco 的能力。随着组织采用更复杂的环境，它们往往需要跨多个系统集中威胁检测与响应。这正是 Falcosidekick 的强项：它充当 Falco 与庞大第三方生态之间的桥梁，包括日志服务、聊天平台、告警工具与可观测性系统。

通过把 Falco 接到这些服务，Falcosidekick 支持：

- **丰富的上下文告警**：带有元数据的 Falco 事件可以发送到 [**Slack**](https://github.com/falcosecurity/falcosidekick/blob/master/docs/outputs/slack.md)、[**Elasticsearch**](https://github.com/falcosecurity/falcosidekick/blob/master/docs/outputs/elasticsearch.md)、[**Prometheus**](https://github.com/falcosecurity/falcosidekick?tab=readme-ov-file#prometheus) 或 [**SIEM**](https://github.com/falcosecurity/falcosidekick?tab=readme-ov-file#siem) 等系统，让团队能快速响应可疑行为。
- **合规与数字取证**：事件数据可以记录并保存下来，用于审计、数字取证或合规，从而在威胁出现时能做更深入的调查。
- **自动化与响应**：可以用 Falcosidekick 针对特定检测自动化[**工作流**](https://github.com/falcosecurity/falcosidekick?tab=readme-ov-file#workflow)，或运行任意 [**FaaS**](https://github.com/falcosecurity/falcosidekick?tab=readme-ov-file#faas--serverless) 脚本来降低风险。

举例来说，如果 Falco 检测到容器里运行了一个预期之外的进程，这条增强后的事件可以发送到 Slack 这样的聊天平台，给安全团队提供评估现场所需的上下文。这种扇出（fan-out）模型确保你不会漏掉关键告警，而把事件转发到多个平台的能力有助于优化威胁响应策略。

### Falco Talon

另一种思路是在零信任模型下使用 [**Falco Talon**](https://github.com/falco-talon/falco-talon)，根据预定义的 Falco 规则对意外系统行为做实时响应的自动化。这种做法不单纯依赖已知攻击签名，而是专注于检测系统内对预期行为的偏离。

在这种思路下，你可以为操作系统、容器与进程的正常行为定义 Falco 规则。一旦出现预期行为之外的情况，就可以触发 Falco Talon 动作来立即缓解威胁，例如：

- [**优雅终止**](https://docs.falco-talon.org/docs/actionners/list/#kubernetesterminate)一个 Kubernetes 工作负载。
- 用 [**Network Policy**](https://docs.falco-talon.org/docs/actionners/list/#kubernetesnetworkpolicy) 隔离 Pod 网络。
- 根据具体威胁触发额外的监控或[**日志**](https://docs.falco-talon.org/docs/actionners/list/#kuberneteslog)。

这种做法非常适合在需要严格控制的环境里落实监管合规，例如 PCI DSS 或 SOC 2。它的好处是对 Falco 规则的更新频率要求较低，因为它并不重度依赖威胁情报源或已知行为清单。但采用这种方式需要深入理解系统的正常行为，否则过于激进的规则会造成意外中断。

下图示意三个工具各自在链路中的位置：

{{< figure src="/images/posts/cncf/1022-managing-threat-intelligence-in-falco/01-three-tools.svg"
    caption="Falco 负责检测，Falcosidekick 把告警扇出到下游系统，Falco Talon 在检测命中后执行处置动作，falcoctl 则从 OCI registry 拉取规则与插件、管理它们的版本。" >}}

### Falcoctl：简化规则管理与威胁情报

[**Falcoctl**](https://github.com/falcosecurity/falcoctl) 是一个命令行工具，用于简化 Falco 规则与插件的生命周期管理。有效管理和更新 Falco 规则，对跑在演进的威胁前面至关重要，falcoctl 让从业者可以：

- **安装、更新或降级 Falco 规则**：无论是为了应对新出现的威胁而更新规则，还是因为误报要回滚到上一版本，falcoctl 都让这个过程很顺畅。
- **管理 Falco 插件**：随着插件生态持续增长，falcoctl 帮助以最小停机完成插件的安装、升级与管理，让 Falco 能接入更多工具与数据源。

Falcoctl 支持用 [**符合 OCI 规范的 registry**](https://opencontainers.org/) 管理规则与插件，用户可以自定义或官方来源拉取制品。这对大型组织维护自定义规则或精选威胁情报源尤其有用。例如，你可以在 Falco 实例里维护一份已知恶意二进制的清单。如果 Falco Talon 因为误报错误地拦下了一个合法进程，falcoctl 让你能快速回滚到规则的上一个版本，而不致中断业务。

这种灵活性让 falcoctl 成为在动态的云原生环境中同时管理威胁情报与合规要求的关键工具。

> 💡 **译注**：把规则当成 OCI 制品来分发，解决的是「规则也是一种软件」这个常被忽略的问题。手工 `git clone` + 挂载 ConfigMap 的做法无法回答「线上跑的是哪个版本的规则、那次误报改的哪一条、怎么回滚」；一旦规则有了 tag 和 digest，规则变更就能和镜像一样走审计与灰度，而这恰恰是审计 PCI DSS、SOC 2 时最容易被问到的一环。

### 对托管 Falco Feeds 日益增长的需求

管理 Falco 规则的生命周期，对于适应不断变化的安全威胁、合规标准与基础设施需求至关重要。然而，许多从业者在高效处理自定义规则、更新威胁情报源、以及降低生产环境噪音方面都遇到困难。为应对这些痛点，托管的 Falco Feeds 可以提供一种方案。

Falco feeds 让用户维护用于威胁检测、合规落实等的规则保持最新。托管 Falco Feeds 不需要你手工更新 IP 地址清单、复杂宏或监管合规规则，而是通过持续交付精选后的规则更新来简化这一过程。托管 feed 确保你的 Falco 实例与以下方面保持同步：

- **演进的威胁态势**：当新的漏洞、攻击向量与威胁行动被发现时——例如 [**SCARLETEEL**](https://www.youtube.com/watch?v=swx-Kwyz410) 与 [**CRYSTALRAY**](https://sysdig.com/blog/crystalray-rising-threat-actor-exploiting-oss-tools/)——托管 feed 帮助你在无需人工干预的情况下更新检测机制。
- **合规标准**：对于要求符合 PCI DSS、SOC2、FedRAMP、NIS2 或 GDPR 等框架的行业，托管 feed 可以提供预构建的规则集，自动落实这些标准。

### 2024 Falco 调研：了解你如何管理 Falco 规则

随着 Falco 在 CNCF 毕业之后继续成熟，我们很想了解社区是如何管理自己的 Falco 实例的，尤其是在威胁态势与合规要求不断演进的背景下。我们发起了 [**2024 Falco 调研**](https://falco.org/blog/community-survey-2023/)，以了解 Falco 在生产环境中的使用情况、采用了哪些工具（例如 Falcosidekick、Falco Talon 或 falcoctl）、以及自定义规则是怎么管理的。

现在正是参与的时候——为 Falco 社区做贡献，在 2024 Falco 调研中分享你的见解，帮助塑造这个重要 CNCF 项目的未来。

我们希望回答的问题包括：

- 用户是重度依赖 Falcosidekick 做自动响应，还是由 Falco Talon 在实时威胁缓解中唱主角？
- 团队如何管理自定义规则的更新？
- Falco 如何帮助解决组织的痛点，尤其是在 Kubernetes 安全与合规方面？

# 结论

Falco 是保护云原生环境的强大工具，但管理它的规则与威胁情报对许多组织来说是一项持续的挑战。无论你是通过 Falcosidekick 集成第三方服务、用 Falco Talon 自动化实时响应，还是用 falcoctl 简化生命周期管理，都有现成的方案来满足安全从业者不断演进的需求。

随着我们继续在 Falco 的能力上构建，由 Sysdig 提供的全托管 Falco Feeds 提供了一条路径：无需手工更新或改配置的摩擦，也能跑在新生威胁与复杂合规要求前面。[Falco Feeds](https://sysdig.com/opensource/falco/) 让用户既能发挥开源 Falco 的能力与灵活性，又能用上由 [Sysdig Threat Research Team](https://sysdig.com/threat-research/) 支撑的、专家编写的检测规则，实现企业规模的实时威胁检测。

---

## 总结

- **先分清职责**：Falcosidekick 是「出口」，负责把事件送到 Slack / Elasticsearch / Prometheus / SIEM；Falco Talon 是「手」，负责终止、隔离、补日志；falcoctl 是「供给」，负责规则的版本与分发。三者解决的是完全不同的问题，不要指望一个工具包办。
- **两种检测哲学**：签名式（依赖威胁情报与已知行为清单，需要频繁更新规则）与基线式（定义正常行为、检测偏离，规则稳定但需要摸清系统）。前者适合快速覆盖已知攻击，后者适合强合规环境；实战里通常是两者叠加。
- **误报是长期成本**：规则越贴近威胁情报，误报越多。falcoctl 的规则回滚能力是控制这项成本的关键——没有回滚路径就不要上自动阻断。
- **自动处置要留后路**：Falco Talon 的动作具有破坏性（终止工作负载、改网络策略），上线前应先在非生产环境验证规则精度，并保留「只告警不处置」的观察期。
- **托管 feed 换的是人力**：托管 Feeds 的价值不在规则本身多强，而在于把「跟踪新威胁 + 跟进合规框架变更」的持续投入外包出去；代价是对供应商的依赖。
