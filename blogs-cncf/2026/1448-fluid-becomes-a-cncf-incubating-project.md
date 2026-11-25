# Fluid 晋升为 CNCF 孵化项目

> 原文标题：Fluid Becomes a CNCF Incubating Project
> 原文链接：https://www.cncf.io/blog/2026/03/24/fluid-becomes-a-cncf-incubating-project/
> 发布日期：2026-03-24
> 原文作者：Fluid Project Team

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，Fluid 由 Sandbox 晋升为 **Incubating** 项目；项目 2020 年 9 月由南京大学、阿里云与 Alluxio 社区联合发起，2021 年 5 月进入 Sandbox。
- Fluid 把「弹性数据集（elastic dataset）」当作 Kubernetes 里的一等资源，在 CSI 之上补齐数据集版本、访问控制、预处理、动态挂载与数据加速这些 CSI 本身不提供的能力。
- 三句口号对应三个技术目标：**Anyway**（存储厂商不必深入理解 CSI 或 Golang 就能接入）、**Anywhere**（HDFS / S3 / GCS / CubeFS 在云、边、Serverless 间统一加速）、**Anytime**（运行时可增删数据源且不中断服务）。
- 2024 年 12 月 CNCF 技术全景雷达把 Fluid 与 Kubeflow 一起列为 **Adopt**；社区规模为 1.9k stars、979 contributors、250 issues、116 PR、28 个 release。
- 生产用户覆盖小米、阿里巴巴、网易、中国电信、地平线、微博、哔哩哔哩、360、作业帮、嬴彻科技、虎牙、OPPO、云知声、深势科技、聚宽等；地平线表示厂商中立与跨命名空间缓存共享帮其避免云厂商锁定、省下约 **40%** 的跨云带宽成本。
- 下一阶段目标是把 Fluid 演进为「智能弹性数据平台」，重点探索大模型推理场景下 KVCache 的智能调度与编排。

## 导读

Kubernetes 通过 CSI 解决了「能不能挂上存储」，但没有解决「数据怎么更快、更省、更靠近计算」。Fluid 就是在 CSI 之上加一层数据编排：把数据集抽象成资源、把缓存做成可插拔的 runtime、把 Pod 调度到有缓存副本的节点上。这篇公告说明了 TOC 投票结果、项目的三大设计目标、核心组件分工，以及从 Sandbox 到 Incubation 这五年里积累的用户与社区数据。读者可以从中看到一个数据密集型 AI 平台在 Kubernetes 上真正的瓶颈位置，以及 Fluid 选择在哪一层切入。

---

[CNCF 技术监督委员会](https://www.cncf.io/people/technical-oversight-committee/)（TOC）已投票通过，接纳 [Fluid](https://www.cncf.io/projects/fluid/) 成为 CNCF 孵化项目。

### Fluid 是什么？

Kubernetes 通过容器存储接口（Container Storage Interface，CSI）提供了数据访问层，让工作负载可以连接各类存储系统。但在某些场景下，用户还需要额外能力，例如数据集版本管理、访问控制、预处理、动态挂载与数据加速。

为满足这些需求，南京大学、阿里云与 Alluxio 社区共同推出了 Fluid —— 一个云原生数据编排与加速系统，它把「弹性数据集」当作一等资源。Fluid 在 Kubernetes 环境中增加了一层数据抽象，从而改善数据密集型工作负载的数据流动与管理。

> 💡 **译注**：CSI 只规定了「挂载」这一个动作的接口，它既不关心同一份数据被几个 Pod 同时读、也不关心副本放在哪个节点、更不会在 Pod 调度时考虑缓存命中。Fluid 之所以要另建一层，是因为数据密集型负载的性能瓶颈往往不在这块盘有多快，而在**数据离计算有多远**、以及**同一份数据被重复拉取了多少次**。这一层的价值是把「缓存位置」变成调度器可见的信息。

Fluid 的愿景是 **Data Anyway, Anywhere, Anytime**：

- **Anyway**：Fluid 关注数据的可访问性。存储厂商可以灵活、简单地集成本方存储客户端，不需要深入掌握 Kubernetes CSI 或 Golang 编程。
- **Anywhere**：Fluid 支持异构计算环境（云、边缘、Serverless），从而在不同基础设施之间实现高效的数据访问。它借助 Alluxio、JuiceFS、Vineyard 等缓存引擎，加速对 HDFS、S3、GCS、CubeFS 等各类存储系统的访问。
- **Anytime**：数据源可以在运行时动态调整，数据科学家因此能在 Kubernetes 环境中按需增删存储数据源，而不中断服务。

### Fluid 的关键里程碑与生态发展

Fluid 最初是南京大学、阿里云与 Alluxio 社区于 2020 年 9 月联合发起的项目，目标是为云原生环境下的数据密集型 AI 应用提供高效、弹性、透明的数据访问能力。2021 年 [5 月](https://github.com/fluid-cloudnative/fluid)，Fluid 被正式接纳为 CNCF Sandbox 项目。

加入 CNCF 以来，Fluid 快速成长，持续发布多个重要版本，在**弹性数据缓存扩缩容**、**异构数据源统一访问**、**应用无感知调度**等关键能力上取得显著突破，同时提升了 AI 与大数据工作负载在云原生平台上的运行效率。

Fluid 的核心设计理念与技术创新获得了学术层面的高度认可，相关成果发表在数据库与计算机系统领域的顶级会议和期刊上，例如 [IEEE TPDS 2023](https://fluid-cloudnative.github.io/blog)。

2024 年 12 月，在 KubeCon + CloudNativeCon 北美站上，[CNCF 发布了《2024 技术全景雷达报告》](https://www.cncf.io/reports/cncf-technology-landscape-radar-2024/)，Fluid 与 Kubeflow 等项目一同被列为「**Adopt**」，成为云原生 AI 与大数据领域的事实标准之一。

如今，Fluid 已在全球多个行业和地区被广泛采用，用户涵盖主流云服务商、互联网公司与垂直技术公司。部分 Fluid 用户包括**小米、阿里巴巴集团、网易、中国电信、地平线、微博、哔哩哔哩、360、作业帮、嬴彻科技、虎牙、OPPO、云知声、深势科技、聚宽**等。使用场景覆盖但不限于 AIGC、大模型、大数据、混合云、云端开发机管理与自动驾驶数据仿真等。

### 维护者寄语

「Fluid 晋升为孵化项目，我们深感荣幸。当初发起 Fluid 的初衷，是填补云原生架构中计算与存储之间的空隙，让数据能像『流体』一样在云上自由流动。活跃的社区发展与广泛的用户采用验证了我们的愿景。我们将继续推动云原生数据编排技术的演进，尤其是在探索大模型推理场景下 KVCache 的智能调度与编排方面，致力于让数据更高效、更智能地服务于各类应用。」

**— Gu Rong（南京大学），Fluid 社区主席兼联合创始人**

「从 Sandbox 到 Incubation，『缓存也需要弹性』这个理念得到了广泛认可。未来我们将继续推动 Fluid 成为云原生数据编排的标准，让数据科学家能专注于模型创新。」

**— Che Yang（阿里云），Fluid 社区维护者兼联合创始人**

「Fluid 是连接 AI 计算框架与分布式存储系统的关键桥梁。看到 Fluid 从 Sandbox 成长为孵化项目，我们倍感自豪。这一里程碑证明，在 Kubernetes 之上构建标准化的数据抽象层符合行业趋势。」

**— Fan Bin（Alluxio Inc.），Alluxio 开源社区维护者**

### TOC 赞助人的支持

TOC 为云原生社区提供技术领导。它定义并维护基金会的技术愿景，批准新项目，并在各成熟度层级上对项目进行治理。TOC 还负责把项目对齐到整体生态中，制定跨领域的标准与最佳实践，并与最终用户合作以确保长期可持续性。按其章程，TOC 会评估并支持项目满足孵化要求、继续向毕业推进。

「Fluid 晋升到孵化阶段，既反映了它的技术成熟度，也反映了我们在云原生环境中看到的、对更强数据编排能力的明确需求。随着 AI 与数据密集型工作负载在 Kubernetes 上持续增长，像 Fluid 这样的项目以务实、可扩展、社区驱动的方式连接了计算与存储。TOC 期待在 CNCF 生态中支持该项目的持续演进。」

— **Alex Chircop，CNCF TOC 成员**

「Fluid 展现出的成熟度与 CNCF 孵化的预期高度吻合。采用方访谈显示，Fluid 已在多个大规模生产环境中稳定运行数年，并提供标准化 API，让多个应用能够高效访问与缓存多样化的数据集。此外，Fluid 拥有健康、投入的社区，路线图也明确由采用方反馈驱动。」

— **Katie Gamanji，CNCF TOC 成员**

### Fluid 的主要组件

- **Dataset Controller**：负责数据集抽象与管理，维护数据与底层存储之间的绑定关系及状态。
- **Application Scheduler**：应用调度组件，负责感知数据缓存位置信息，并把应用 Pod 调度到最合适的节点。
- **Runtime Plugins**：可插拔的运行时接口，负责特定缓存引擎（如 Alluxio、JuiceFS、Vineyard 等）的部署、配置、扩缩容与故障恢复，扩展性优秀。
- **Webhook**：利用 Mutating Admission Webhook 机制，自动向应用 Pod 注入 sidecar 或 volume 挂载信息，实现对应用的零侵入。
- **CSI Plugin**：为应用 Pod 提供轻量、透明的数据集挂载支持，使 Pod 能通过本地文件系统路径访问缓存数据或远端数据。

下图是这几个组件在数据访问路径上的分层关系：

{{< figure src="/images/posts/cncf/1448-fluid-becomes-a-cncf-incubating-project/01-layers.svg"
    caption="Fluid 的分层数据访问栈：应用不感知缓存，控制面负责调度与注入，Runtime Plugins 管理具体缓存引擎，最底层是异构存储。" >}}

### 社区亮点

这些社区指标说明项目势头强劲、开源治理健康。对一个 CNCF 项目而言，这种参与度能为采用方建立信任、保证长期可持续性，也体现了定义云原生生态的协作式创新。

- 1.9k GitHub Stars
- 116 个 pull request
- 250 个 issue
- 979 位 contributor
- 28 个 Release

### 旅程继续

成为 CNCF 孵化项目是 Fluid 旅程中的一个转折点。Fluid 将继续深化面向生成式 AI 与大数据场景的数据编排能力。为应对 GenAI 应用指数级的增长需求，Fluid 的下一个目标是演进为一个**智能弹性数据平台**：让用户专注于模型创新与数据价值挖掘，而数据分发、缓存加速、资源管理与弹性扩缩容交给 Fluid 处理。

作为 CNCF 孵化项目，Fluid 将继续秉持开源、中立与协作的原则，与全球开发者及生态伙伴一起，让数据在任何时间、任何地点都能自由流动并被高效使用。

### 用户声音

「Fluid 的厂商中立性与跨命名空间缓存共享能力，帮助我们避免了云厂商锁定，并节省了约 40% 的跨云带宽成本。它已经深度集成到我们所有的数据工作流中。」

**— Zhao Ming，地平线 AI 平台负责人**

「在 LLM 模型推理中，远程读取 Safetensors 文件常常导致 I/O 利用率偏低。Fluid 的智能预取与本地缓存技术让我们在不改代码的前提下跑满带宽，充分释放了 GPU 算力。」

**— Zhang Xiang，网易 MaaS 负责人**

作为 CNCF 托管的项目，Fluid 致力于开源、中立与协作的原则。我们邀请全球开发者与生态伙伴加入我们，让数据在任何时间、任何地点都能自由流动并被高效使用。关于各成熟度层级的详细要求，请参阅 [CNCF 毕业标准](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

## 总结

- **Fluid 补的是 CSI 之上的空白**：CSI 解决挂载，不解决缓存位置、数据亲和与数据集治理；Fluid 把这些做成 Kubernetes 资源，让调度器能参与数据决策。
- **三层解耦是这个项目的关键设计**：控制面（Dataset Controller / App Scheduler / Webhook / CSI Plugin）、可插拔 runtime（Alluxio / JuiceFS / Vineyard）、底层异构存储。解耦意味着换存储或换缓存引擎都不需要改应用。
- **晋升依据是可核查的证据**：多年大规模生产部署、多个行业的采用方名单、以及 2024 年技术雷达的 Adopt 评级，而不是功能数量。
- **需要注意的边界**：Fluid 加速的是「重复读取同一份数据」的场景。一次性扫过、无复用特征的数据管道，加缓存层收益有限，反而多一层运维对象。
- **下一步方向是推理侧的 KVCache**：这与公告中反复提到的「智能弹性数据平台」一致——大模型推理的 KVCache 调度，本质上和数据集缓存是同一类「把热数据放到离计算最近的地方」的问题。
