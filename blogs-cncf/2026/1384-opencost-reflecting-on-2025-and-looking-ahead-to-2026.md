# OpenCost：回顾 2025，展望 2026

> 原文标题：OpenCost: Reflecting on 2025 and looking ahead to 2026
> 原文链接：https://www.cncf.io/blog/2026/01/12/opencost-reflecting-on-2025-and-looking-ahead-to-2026/
> 发布日期：2026-01-12
> 原文作者：Tamao Nakahara（Kubecost）

---

## 核心要点

- OpenCost 在 2025 年发布了 **11 个版本**，其中「Promless」模式让 OpenCost 不再强依赖 Prometheus，可通过 helm 设置的环境变量切换数据源。
- 新增的 **MCP server** 默认开启、零配置，AI agent 可以用自然语言实时查询跨 namespace、Pod、节点的成本数据，并直接产出可读的 Markdown 报告与优化建议。
- 工程侧补齐了三套通用基础设施：类型安全的 **Export** 框架、完整的 **Diagnostics** 框架，以及用带时间戳事件做健康追踪的 **Heartbeat** 系统。
- 三名 LFX mentee 的产出已进入主干：Manas Sivakumar 的集成测试进入 CI 流水线，Adesh Pal 做成了 MCP server，Sparsh Raj 在推进 KubeModel（Data Model 2.0 的基础）。
- 2026 年路线图聚焦三件事：KubeModel 与数据模型改进、AI 用量成本追踪、供应链安全加固。

## 导读

这是一篇项目年度复盘，作者是 OpenCost 社区负责人之一。文章没有停留在「我们又发版了」，而是把 11 个版本拆成可验证的能力项（Promless、MCP server、Export/Diagnostics/Heartbeat 三套框架），再交代导师计划的产出如何真正合入主干，最后给出 2026 年的三条路线。想判断一个 CNCF 孵化项目是否健康，这里提供了一个不错的观察样本：发版节奏、新人产出能否落地、以及云厂商是否真的在贡献代码。如果你在跑 Kubernetes 成本分摊，Promless 与 MCP server 这两项最值得先看。

---

OpenCost 项目这一年相当有收获：版本发布很密集，我们的 mentee 和贡献者表现出色，KubeCon 上的聚会也很有意思。

如果你刚接触 OpenCost：它是一个开源的成本与资源管理工具，属于云原生计算基金会（CNCF）的孵化（Incubating）项目。它由 IBM Kubecost 创建，至今仍由 IBM Kubecost、Randoli 以及包括各大云厂商在内的广泛合作伙伴社区共同维护和支持。

### OpenCost 的版本发布

OpenCost 项目在 2025 年[发布了 11 个版本](https://github.com/opencost/opencost/releases)。这些版本带来了新功能和新能力，改善了用户和贡献者双方的体验。几个亮点如下：

- [Promless：](https://github.com/opencost/opencost/pull/3166) OpenCost 可以配置为不依赖 Prometheus 运行，相关配置通过环境变量完成，可用 helm 设置。用户可以用 Collector Datasource（beta）来运行 OpenCost，这条路径不需要 Prometheus。
- OpenCost MCP server：AI agent 现在可以用自然语言实时查询成本数据。它们可以分析跨 namespace、Pod 和节点的支出模式，自动生成成本报告与建议，并基于 OpenCost 数据提供其他洞察。
- Export 系统：项目现在有了一套通用的导出框架，可以类型安全地导出成本数据。
- Diagnostics 系统：OpenCost 有了完整的诊断框架，包含接口、runner 和导出能力。
- Heartbeat 系统：可以用带时间戳的 heartbeat 事件做系统健康追踪，并用于导出等场景。
- 云厂商：在帮助用户追踪云与多云指标方面持续改进。感谢 Oracle 的贡献（包括为我们的 demo 提供托管），也感谢 DigitalOcean 在近期云服务商工作上投入的贡献。

感谢让这些版本得以落地并取得成功的维护者和贡献者，其中也包括我们的 mentee 和社区贡献者。

下面这张图把 2025 年的改动放在一起看：引擎本体没变，变的是它两侧——数据从哪来（Promless）、结果往哪去（MCP server 与 Export）：

{{< figure src="/images/posts/cncf/1384-opencost-reflecting-on-2025-and-looking-ahead-to-2026/01-datasource-decoupling.svg"
    caption="OpenCost 的数据源与消费端解耦：Promless 把 Prometheus 从「架构前提」降为可选实现，MCP server 与 Export 框架则新增了两条成本数据的消费路径。" >}}

> 💡 **译注**：为什么「Promless」是一件值得单独拎出来的事？OpenCost 的成本计算本质上是对 Prometheus 里已有的资源用量指标做二次归集，所以长期以来它必须挨着一个 Prometheus 跑。对已经建了完整监控栈的团队这无所谓，但对「只想看成本、不想为此再养一套 TSDB」的用户，这份依赖就是实打实的门槛——多一套存储、多一份内存、多一条需要维护的抓取链路。把数据源抽象成可替换的 Collector Datasource，等于把「成本可观测」从「监控栈的附属功能」变成可以独立部署的能力，这也是为什么它被放在亮点第一条。

### 导师计划与社区管理

我们的项目通过 Linux Foundation 做导师计划已经有一段时间了，mentee 们持续为社区带来创新和支持。Manas Sivakumar 是 2025 年夏季的 mentee，负责为 OpenCost 的企业级就绪性编写集成测试。Manas 的工作现在已经进入 OpenCost 的集成测试流水线，会覆盖未来所有的贡献。

- mentee Adesh Pal 凭 [OpenCost MCP server](https://opencost.io/blog/opencost-mcp-server) 一鸣惊人。这个 MCP server 现在是默认自带的，不需要任何配置。它会输出关于指标的、人类可读的 Markdown，以及一步步的改进建议。
- Sparsh Raj 在社区里已经待了一段时间，是我们最近一期的 mentee。Sparsh 写了一篇关于 [KubeModel](https://opencost.io/blog/introducing-kubemodel) 的博客——它是 OpenCost 数据模型 2.0（Data Model 2.0）的基础。Sparsh 的工作将满足对健壮、可扩展数据模型的需求，这个模型要能应对 Kubernetes 的复杂性和不断变化的资源。
- 社区方面，Tamao Nakahara 加入 IBM Kubecost 团队几个月，贡献开源与开发者体验方面的专长。Tamao 帮助组织了定期的 OpenCost 社区会议，牵头推进活动、网站和文档相关的事项。在网站上，Tamao 改善了新用户和老用户的体验，并邀请 Ginger Walker 一起清理文档。

### 活动与演讲

作为 CNCF 孵化项目，OpenCost 参加了 KubeCon 的关键场次。最近一次是 KubeCon + CloudNativeCon Atlanta 2025，来自 IBM Kubecost 的维护者 Matt Bolt 用一场 Project Lightning Talk 开启了那一周。当天的一场同址活动中，贡献公司 Randoli 的 CTO Rajith Attapattu 也做了一场关于 OpenCost 的演讲。Dee Zeis、Rajith 和 Tamao 还在 Project Pavilion 的 OpenCost 展台回答了提问。

这一年更早的时候，团队也去了 London 和 Japan 两场 KubeCon + CloudNativeCon，做了演讲并运营 OpenCost 展台。

### 2026！

新的一年 OpenCost 有什么计划？除了在未来的 KubeCon + CloudNativeCon 上和大家见面，我们还有几个路线图亮点值得期待。前面提到，我们的 LFX mentee Sparsh 正在做 KubeModel，这对 OpenCost 数据模型的改进很关键。随着 AI 的采用持续扩大，团队也在构建追踪 AI 用量的成本核算能力。最后，供应链安全改进是一项优先事项。

期待明年在社区里见到更多朋友！

---

## 总结

- **发版密度只是表象，能力才是**：11 个版本里真正改变使用门槛的是 Promless——它把「必须部署 Prometheus」这个前置条件去掉了，让 OpenCost 可以独立成一套成本观测组件。
- **MCP server 是交付形态的变化**：成本数据不再只能通过 UI 或 API 消费，AI agent 可以用自然语言查询并直接产出报告与建议，默认零配置意味着它不需要额外的运营成本。
- **通用框架比单个功能更有长期价值**：Export、Diagnostics、Heartbeat 三者都是「给别人用的基础设施」，贡献者能基于它们扩展，而不必每次从零实现导出或诊断。
- **导师计划的成果要看是否合入主干**：三名 mentee 的产出分别落在 CI 流水线、默认自带功能、数据模型基础层，这类可验证的落地比「完成了实习」更有说服力。
- **2026 的三条线索指向同一个方向**：KubeModel 解决「模型能不能表达复杂资源」，AI 用量成本解决「新的花钱方式怎么算」，供应链安全解决「这套工具本身可信不可信」。
