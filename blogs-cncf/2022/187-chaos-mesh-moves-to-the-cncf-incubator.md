# Chaos Mesh 进入 CNCF 孵化阶段

> 原文标题：Chaos Mesh moves to the CNCF Incubator
> 原文链接：https://www.cncf.io/blog/2022/02/16/chaos-mesh-moves-to-the-cncf-incubator/
> 发布日期：2022-02-16

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，接纳 Chaos Mesh 为 CNCF 孵化项目。
- Chaos Mesh 最初是为开源分布式数据库 TiDB 打造的测试平台，如今是面向 Kubernetes 的混沌工程平台。
- 自 2020 年 7 月进入 Sandbox 以来，Chaos Mesh 完成了 2 个大版本（v1.0、v2.0）与 30 个次要版本。
- 关键能力包括 Chaos Dashboard、原生 Workflow 引擎、基于 Kubernetes RBAC 的授权机制，以及 StressChaos、DNSChaos、JVMChaos、AWSChaos、GCPChaos、HTTPChaos 等故障类型。
- 已有 50+ 组织采用 Chaos Mesh，包括 ByteDance、DataStax、Percona、Prudential、NetEase Fuxi、RabbitMQ、SHAREit、XPeng Motors；Azure Chaos Studio 也把它集成进了 SaaS 服务。
- 项目体量：4.5K GitHub Stars、1.3K commits、800+ 已关闭 issue、来自 60+ 组织的 125+ 贡献者、32 个 release。

## 导读

这是一条项目毕业典礼性质的消息，但它顺带把 Chaos Mesh 的骨架讲清楚了：为什么它「天生」就适合 Kubernetes（用 CRD 定义混沌对象），以及它由哪几个组件分工完成一次混沌实验。文章给出的判断是，混沌工程的价值不在「制造故障」这个动作，而在于把「系统能不能扛住意外」变成可以提前验证、可以自动化回归的工程实践。读完你能知道 Chaos Mesh 现在的能力边界、谁在用，以及团队接下来要补的三块能力。

---

CNCF 技术监督委员会（TOC）已投票通过，接纳 Chaos Mesh 为 CNCF 孵化项目。

[Chaos Mesh](https://chaos-mesh.org/) 最早是作为开源分布式数据库 TiDB 的测试平台而创建，如今是一个多功能的混沌工程平台，用于在 Kubernetes 环境中编排混沌实验。它帮助识别潜在故障点，从而确保 Kubernetes 基础设施能够承受意外中断。

自 2020 年 7 月被接纳进入 CNCF Sandbox 以来，Chaos Mesh 完成了两个大版本（v1.0 与 v2.0）和 30 个次要版本，在可观测性、功能与安全方面带来了显著改进。以下是一些亮点特性：

- Chaos Dashboard：一个可视化组件，帮助用户通过 Web UI 管理并监控混沌实验。
- 原生 Workflow 引擎：用于定义混沌场景，管理一组混沌实验以及应用的状态检查。
- 更强大、更全面的混沌模拟，覆盖 StressChaos、DNSChaos、JVMChaos、AWSChaos、GCPChaos、HTTPChaos 等。
- 基于 Kubernetes RBAC 权限策略的授权机制。

已有 50 多个组织采用 Chaos Mesh 来测试并提升其分布式系统的韧性。采用者包括 [ByteDance](https://www.bytedance.com/)、[DataStax](https://www.datastax.com/)、[Percona](https://www.percona.com/)、[Prudential](https://www.prudential.com.sg/wedopulse)、[NetEase Fuxi](https://hr.163.com/product.html/fuxi)、[RabbitMQ](https://www.rabbitmq.com/)、[SHAREit](https://www.ushareit.com/)、[XPeng Motors](https://www.xiaopeng.com/) 等等。此外，Microsoft Azure Chaos Studio 这类云服务已把 [Chaos Mesh 集成](https://docs.microsoft.com/en-us/azure/chaos-studio/chaos-studio-tutorial-aks)进其 SaaS 方案，让用户可以往 AKS 集群里注入故障。[这些公司中的许多家](https://chaosmesh.devstats.cncf.io/d/21/prs-authors-companies-table?orgId=1)也在向项目回馈贡献。

「Chaos Mesh 建立在 Kubernetes CRD 之上，这本身就给了项目一个领先的身位，」[NetEase Fuxi](https://hr.163.com/product.html/fuxi) 的高级质量保证工程师 Hui Zhang 说。「它提供了细粒度的混沌能力、统一的 UI——Chaos Dashboard，以及增强的可观测性和精确的故障作用域控制。所有这些都由一个开放、协作、活跃的社区驱动。」

「Chaos Mesh 提供了丰富的故障模拟手段，帮助基础设施团队提前验证高可用、网络丢包、双向同步等场景，从而挖出方案缺陷、降低风险，」XPeng Motors 的首席工程师 Hengliang Tan 说。「它也帮助我们的团队降低测试成本。」

「我们构建 Chaos Mesh 的初衷很简单——让混沌工程变得更容易，从而让复杂的系统变得像它应有的那样有韧性，」Chaos Mesh 的 maintainer 与联合创始人 Cwen Yin 说。「社区和生态的力量是实现这一目标的关键。看到 Chaos Mesh 成为孵化项目，我们非常兴奋。CNCF 是云原生生态的驱动力，在社区的支持和指导下，我们会继续把混沌工程推进下去。」

Chaos Mesh 采用 Kubernetes 架构，用 Kubernetes CustomResourceDefinitions（CRD）来定义混沌对象。它也能与 Argo、Grafana、Prometheus 等其他云原生项目紧密集成，让混沌实验更易管理、更可定制、更可观测。

**主要组件：**

- **Chaos Dashboard**：Chaos Mesh 的可视化组件。Chaos Dashboard 提供一组易用的 Web 界面，用户可以通过它操作并观察混沌实验。
- **Chaos Controller Manager**：Chaos Mesh 的核心逻辑组件。Chaos Controller Manager 主要负责调度与管理混沌实验。
- **Chaos Daemon**：主要的执行组件。Chaos Daemon 以 [DaemonSet](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/) 模式运行，默认拥有 Privileged 权限（可以关闭）。
- **Chaosd**：一个向非 Kubernetes 节点注入故障的工具包。

> 💡 **译注**：Chaos Daemon 之所以默认要 Privileged，是因为它注入的故障大多发生在容器边界之外：改目标 Pod 的 `netns` 做网络延迟、写 cgroup 限制 CPU/内存、挂载或篡改文件系统。这些操作在普通容器权限下根本碰不到，所以只能以特权 DaemonSet 的形式在节点上运行。这也是它在安全评审里最容易被卡住的一环——文档特意标注「可以关闭」，实际含义是：关掉之后只剩不依赖特权的那部分故障类型可用，选型时要按需要保留的故障类型反推权限，而不是反过来先禁用再抱怨功能缺失。

{{< figure src="/images/posts/cncf/187-chaos-mesh-moves-to-the-cncf-incubator/01-components.svg" caption="一次混沌实验的路径：用户在 Chaos Dashboard 或 YAML 里提交混沌对象（CRD），Chaos Controller Manager 将其调度为具体动作，Chaos Daemon 以 DaemonSet 形式运行在目标节点上、借助特权执行真实的故障注入；非 Kubernetes 节点则由 Chaosd 覆盖。" >}}

**值得注意的里程碑：**

- 4.5K GitHub Stars
- 1.3K commits
- 800+ 已关闭 issue
- 来自 60+ 组织的 125+ 贡献者
- 32 个 Release
- 50+ 采用者

「没有哪个云原生部署是完美的——故障总会发生，所以用混沌工程建立韧性文化，能为组织省下时间和金钱，」CNCF 的 CTO Chris Aniszczyk 说。「我们非常期待看到 Chaos Mesh 作为孵化项目如何成长，并影响混沌与韧性工程这一领域的现状。」

Chaos Mesh 有完整的[路线图](https://github.com/chaos-mesh/chaos-mesh/blob/master/ROADMAP.md)，团队正在积极增加新特性与功能，同时改进整体的混沌体验。团队正在努力提供高效的状态校验机制与报告能力，以提升易用性与可观测性。对 Workflow 引擎的持续优化，将让用户能借助 Chaos Mesh 走完一个完整的混沌工程循环。丰富所支持的故障类型、尽可能覆盖云原生系统中真实会发生的故障，将提升功能与可扩展性。此外，团队还会提供插件机制，让用户自由扩展自己的故障类型，并把自研插件与混沌场景发布到 Chaos Mesh。

作为 CNCF 托管的项目，Chaos Mesh 属于一个与其技术利益一致的中立基金会，也属于更广泛的 Linux Foundation——后者提供治理、市场支持与社区推广。Chaos Mesh 加入了这些孵化阶段的技术：Argo、Buildpacks、CloudEvents、CNI、Contour、Cortex、CRI-O、Dragonfly、emissary-ingress、Falco、Flux、gRPC、KEDA、KubeEdge、NATS、Notary、OpenTelemetry、Operator Framework、Rook、SPIFFE、SPIRE 与 Thanos。关于每个成熟度等级的要求，请参阅 [CNCF Graduation Criteria](https://github.com/cncf/toc/blob/master/process/graduation_criteria.adoc)。

## 总结

- **CRD 是 Chaos Mesh 的结构性优势，而不是实现细节。** 混沌对象一旦成为 Kubernetes 资源，就自然继承了 RBAC、GitOps、审计日志与 kubectl 工作流——不需要另造一套权限和版本管理体系。这也是它能比早期混沌工具更快进入企业环境的原因。
- **组件分工决定了权限边界。** Dashboard 与 Controller Manager 不需要特权，真正需要 Privileged 的只有跑在节点上、负责改 cgroup / netns / 注入 JVM agent 的 Chaos Daemon；理解了这一点，才能合理地给三者配置不同的安全策略。
- **适用边界：它是 Kubernetes 原生的。** 非 Kubernetes 节点要靠 Chaosd 覆盖，跨集群、跨云的统一编排并不在它当前的能力范围内；如果你的资产一半在物理机、一半在集群里，得先想清楚故障实验的覆盖面。
- **容易踩的坑：把「注入成功」当成「验证完成」。** 混沌实验的产出不是故障本身，而是「系统在该故障下的表现是否符合预期」；没有与之配套的状态校验与可观测性，实验只会变成随机扰动。
- **路线图透露的短板：** 状态校验、报告、Workflow 编排仍在演进，插件机制尚未落地——这意味着现在自定义故障类型仍要改代码，而不是装插件。
