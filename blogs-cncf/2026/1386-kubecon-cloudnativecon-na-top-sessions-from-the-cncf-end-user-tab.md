# KubeCon + CloudNativeCon 北美站：CNCF 终端用户 TAB 精选议程

> 原文标题：KubeCon + CloudNativeCon NA: Top sessions from the CNCF End User TAB
> 原文链接：https://www.cncf.io/blog/2026/01/15/kubecon-cloudnativecon-na-top-sessions-from-the-cncf-end-user-tab/
> 发布日期：2026-01-15
> 原文作者：CNCF End User TAB

---

## 核心要点

- CNCF 终端用户技术咨询委员会（End User TAB）的 5 位成员各自选出在亚特兰大 KubeCon + CloudNativeCon 北美站上最值得看的议程，共约 **15 场**。
- 主题高度集中在两条线：**AI/ML 负载如何跑好**（推理优化基准、GPU 调度、DRA、Slurm 桥接）与**平台工程如何规模化**（18000 名开发者的临时环境、百万级资源变更管理）。
- 可观测性方向被点名的有：Cortex 1.19 的多租户指标存储、Perses 沙箱项目进展、以及 eBay 用多个 OTel connector/processor 应对 span 基数爆炸的实践。
- 供应链安全是最受触动的一场：用现场短剧演示「扫描器全绿、防火墙正常、mTLS 正确，但编译器被污染」——结论是必须在每一步验证来源，而不只验最终产物。
- 几个值得记住的技术判断：Kubernetes 调度器需要从「一次一个 Pod 一个节点」演进到「一组 Pod 一组节点」；DRA 已 GA；LTS 的争议核心是「安全修复」还是「稳定性」。

## 导读

这是一篇议程推荐合集，形式是「每位 TAB 成员各挑几场 + 一段推荐语」。它的价值不在于新闻性，而在于提供了一个来自**大规模终端用户**视角的筛选器：什么样的议题值得平台团队真的花时间看。文中反复出现的关切——推理成本、GPU 调度粒度、配置渐进发布、临时环境供给、LTS 边界——基本就是 2025 年底云原生平台团队实际在解决的问题清单。读的时候建议按主题跳读，而不是按人顺序读；如果你只关心 AI 基础设施，Kenta Tada 与 Ricardo Rocha 的部分信息密度最高。

---

2025 年云原生领域有显著进展，AI 是绝对的重点，但在许多其他方向上也有新项目和终端用户报告。和往常一样，KubeCon 是我们观察进展的关键场所之一：项目报告、终端用户展示自己的技术栈与用例、以及赞助商展区里的厂商，都在这里交汇。

本文以回顾 2026 年初刚结束的 KubeCon + CloudNativeCon 北美站（亚特兰大）来开启新的一年，精选了 [CNCF 终端用户技术咨询委员会（TAB）](https://www.cncf.io/people/end-user-technical-advisory-board/)部分成员的推荐议程。

### Alolita Sharma

有意思的议程太多了，要挑出最喜欢的几场真的很难 😀 进入我清单的包括：

**议程标题：** Benchmarking GenAI Foundation Model Inference Optimizations on Kubernetes（在 Kubernetes 上对 GenAI 基础模型推理优化做基准测试）

「对 LLM 部署而言，把推理成本降到最低，是所有运行推理流水线的组织在成本可观测性、成本管理和基础设施容量管理上的关键一环。来自 Capital One 的 Sachin Mathew Varghese 和来自 Google 的 Brendan Slabe 把这场演讲聚焦在优化技术上——用标准化的方式度量和基准测试推理性能，并带大家走读了一个 Kubernetes SIG 项目，用它对 GenAI 基础模型推理做基准测试。」

**议程标题：** Discover Cortex: High Scalability Metrics in 2025（了解 Cortex：2025 年的高可扩展指标）

「Cortex 是 CNCF 可观测性项目生态里的关键技术，为 OpenTelemetry 与 Prometheus 指标可观测性提供高可扩展的多租户存储方案。这场维护者演讲由来自 Apple 的 Friedrich Gonzalez、Charlie Le、Alolita Sharma 和来自 AWS 的 Anand Rajagopal 主讲，聚焦 1.19 版本的关键特性、项目路线图的下一步以及社区情况。」

**议程标题：** Project Lightning Talk: Perses: Update（项目闪电演讲：Perses 更新）

「Perses 是一个令人期待的沙箱项目，做的是可观测性可视化，在云原生可观测性版图里值得关注。核心维护者 Augustin Husson 在这场演讲中介绍了新特性和社区成长方面的进展。」

**议程标题：** Retrofitting OTEL Collectors & Prometheus – How To Overcome Scale/Design Limitations（改造 OTel Collector 与 Prometheus：如何突破规模与设计限制）

「扩展可观测性数据采集，是应对来自多地域 Kubernetes 集群的 trace span 基数的关键。为每个 Collector 使用多个 OpenTelemetry connector 和 processor，同时还要维持高效的内存占用，这件事与其说是科学，不如说是艺术。这场由 eBay 的 Vijay Samuel 和 Sandeep Raveesh 主讲的演讲，结合长期保留的示例，探讨了一些实现这种优化的方案。」

> 💡 **译注**：为什么「多个 connector + processor 还要省内存」会被形容成艺术？Collector 的每个 processor 都在内存里持有数据副本，tail sampling 这类组件还必须把整个 trace 的 span 攒齐才能决策——也就是说，内存占用和「保留多久、攒多少」直接耦合。串接多个 connector 做扇出时，同一批数据可能同时存在于多条 pipeline 中，峰值内存是叠加的，不是取最大值。eBay 这场讲的正是这个取舍：想提高决策质量就得攒更多，想省内存就得放弃部分上下文，中间没有免费的解。

### Chad Beaudin

**议程标题**：Maintainers Summit（维护者峰会）

「是的，我知道这算作弊，因为它不是一场议程。但这是我第一次参加 Maintainers Summit，体验非常棒。听维护者社区聊他们喜欢什么、更重要的是聊他们正在面对什么困难，感觉很好。另外，著名的 Hallway Track 也很有趣，就是到处认识各个项目的维护者。到处都是热情。」

### Kenta Tada

KubeCon + CloudNativeCon 北美站 2025 呈现了一组很有说服力的议程，处理的是大规模云原生环境下网络、运行时定制和长期可持续性方面不断演进的挑战。随着 Kubernetes 运维逐渐成熟，IPv6 采用、运行时可扩展性和长期支持（LTS）这些主题对可扩展性、可靠性和运维韧性正变得关键。以下三场对终端用户实践者和平台工程师尤其有价值：

**议程标题：** TikTok's IPv6 Journey To Cilium: Pitfalls and Lessons Learned（TikTok 走向 Cilium 的 IPv6 之旅：坑与经验）

「迁移到纯 IPv6 环境对超大规模运营方是一个里程碑，而 TikTok 转向 Cilium 为这次转变提供了难得的第一手观察。这场演讲详细讲述了在纯 IPv6 的 Kubernetes 集群上部署 Cilium 的技术历程，点出了让生产就绪成为可能的坑与工程绕行方案。听众能了解到如何调试 Cilium 网络策略、如何处理 IPv6 特有的 DNS 与 NDP 流量行为，以及如何克服 NodePort 超时这类内核层面的挑战——对正在现代化自己网络栈的团队来说，这些是必需的知识。」

**议程标题：** Container Runtime Customization at Netflix: A Case Study With NRI and OCI Hooks（Netflix 的容器运行时定制：NRI 与 OCI Hooks 案例研究）

「运行时可扩展性至今仍是 Kubernetes 运维中最强大、却也最少被探索的方面之一。在这个案例研究中，Netflix 的工程师揭示了他们如何演进 *Titus*——他们全球规模的容器平台——通过集成 Containerd 的 Node Resource Interface（NRI）和 OCI hooks 来支持复杂、专用的负载，同时保持 Kubernetes 兼容性。这场演讲提供了自定义生命周期管理、网络与存储适配、以及大规模 sidecar 编排的内部视角。对于正在构建或维护自定义运行时层、并寻求灵活性与标准化之间平衡的平台团队，这是必看内容。」

**议程标题：** Shaping LTS Together: What We've Learned the Hard Way（共同塑造 LTS：我们吃过的苦头）

「随着 Kubernetes 渗入受监管和关键业务环境，LTS 正成为平台团队和厂商的关键关切。这个跨厂商圆桌把成员聚在一起，分享在更长的时间跨度上维护 Kubernetes 的运维经验。讨论覆盖了 LTS 范围的定义（安全还是稳定性）、升级路径的管理、依赖的对齐，以及生态协同的培育。对于被要求在上游支持窗口之外继续维护集群的听众——或者关心 Kubernetes 生命周期管理未来的人——这是一场战略性的议程。」

### Ricardo Rocha

**议程标题**：Benchmarking GenAI Foundation Model Inference Optimizations on Kubernetes（在 Kubernetes 上对 GenAI 基础模型推理优化做基准测试）

「模型推理正在慢慢成为许多环境里可能的瓶颈。一致的基准测试是优化所涉及的各个组件与层次的关键一环，这项工作值得跟进。这是本次 KubeCon + CloudNativeCon 上众多围绕推理优化的议程之一，它们帮助了在这个领域挣扎的终端用户。」

**议程标题：** Slurm Bridge: Slurm Scheduling Superpowers in Kubernetes（Slurm Bridge：在 Kubernetes 里获得 Slurm 的调度超能力）

「在 GPU 时代，把云原生环境（本地与公有云）与既有的超级计算机及其他 HPC 环境对接正变得必要。这项工作来自 SchedMD——SLURM 背后的公司——因此值得跟进。」

**议程标题：** DRA is GA! Kubernetes WG Device Management – GPUs, TPUs, NICs and More With DRA（DRA 已 GA！Kubernetes 设备管理工作组：用 DRA 管理 GPU、TPU、NIC 等）

「DRA 将是把新一代加速器和其他专用环境与我们早已习惯的云原生基础设施对接的关键。非常高兴看到它 GA，也很高兴看到所有这些更新与进展。」

**议程标题：** Managing a Million Infra Resources at Spotify: Designing the Platform To Manage Change at Scale（在 Spotify 管理百万级基础设施资源：设计平台以规模化应对变更）

「Spotify 是 Top End User 奖项此前的得主，一直是社区里最重要的终端用户之一，也带来了 Backstage 这样的新工具。听他们讲在这个规模上如何管理变更，对每个人都有帮助，无论你的部署规模多大。」

### Joseph Sandoval

**议程标题：** Evolving Kubernetes Scheduling（演进中的 Kubernetes 调度）

「调度器是 Kubernetes 上跑 AI/ML 时真正见真章的地方。眼下，各团队正拼凑第三方扩展来让 GPU 负载真正跑起来：管理 gang scheduling、拓扑感知、抢占策略。Tune 和 Tyczyński 是核心贡献者，他们展示了社区把这类功能推进上游的路线图。这场演讲的关键洞察是：『Kubernetes 调度器的设计是一次在一个节点上调度一个 Pod，而我们现在需要它一次在一组节点上调度一组 Pod。』这一根本性的架构转变，正是批处理/ML 负载与 K8s 当初为之而生的微服务模式之间的分野，也指明了社区正投入在何处，以让 Kubernetes 成为 AI 负载看不见的底座。」

**议程标题：** Keynote: Supply Chain Reaction: A Cautionary Tale in K8s Security（主题演讲：供应链连锁反应——一个 K8s 安全的警示故事）

「供应链攻击是最可怕的场景，因为你的集群通过了每一项安全扫描，而构建流水线本身已被攻陷。Stacey 和 Adolfo 放弃了标准的幻灯片，改用现场短剧来戏剧化地呈现这一切究竟是怎么发生的：一位工程师无助地看着挖矿恶意软件在他们安全的集群里蔓延。防火墙工作正常。mTLS 配置正确。漏洞扫描器结果干净。这些都不重要，因为编译器本身被污染了。戏剧化的形式奏效，因为它让抽象的威胁变得可感知，也让你在一场本来可能枯燥的安全演讲里始终保持投入。他们用 Sigstore、SLSA 证明和 gittuf 演示 OSPS Baseline，展示了防御手册：在每一步都验证来源，而不只验证最终产物。如果你正在构建开发者信任的平台，这就是为什么供应链安全已经从「有了更好」变成了「入场门槛」。」

**议程标题：** The Evolution of Platform APIs in the Age of LLMs（LLM 时代平台 API 的演进）

「作为 Intuit 的平台产品经理，这场演讲格外突出，因为它处理的是大语言模型（LLM）时代平台 API 正在如何变化：从刚性的定义转向更动态、对话式、『向导式』的交互，开发者与自动化 agent 能以新的方式*消费*平台。这与我的工作高度相关：它凸显了平台工程正在演化的方向——提供模型驱动的接口，而不只是静态 API，让服务的消费、管理和排障变得更加直观。」

**议程标题：** Progressive Configuration Delivery for Zero-Downtime Cloud Workloads（为零停机云负载做配置的渐进式交付）

「作为 Argo 维护者，这场演讲击中了我的软肋，因为它讲的是配置的渐进式交付（不只是代码或镜像），用基于 CRD 的方式把镜像版本与配置交付解耦，并支持按批次/流量分阶段发布配置变更。这类能力正好契合我们管理配置漂移、发布风险和无缝服务更新的需求。当他们详细说明这如何能缩小配置变更在多个服务和集群上的影响范围时，我非常兴奋——这一点也引起了许多其他听众的共鸣！」

**议程标题：** Creating and Maintaining Ephemeral Runtime Environments for 18,000 Developers（为 18000 名开发者创建并维护临时运行时环境）

「这场演讲引起强烈共鸣，因为它呈现了一个把临时环境扩展到 18000 名开发者的真实案例，直接触及我们在 Intuit 看到的那类需求与特性，也与我们对开发者体验和迭代速度的关注一致：提供按需的、隔离的、类生产的运行时环境，能支撑功能迭代速度、降低风险，并提高对部署的信心。」

---

## 总结

- **这是一份「终端用户视角的筛选器」**，不是会议纪要：选片标准是「对平台团队真的有用」，所以 AI 基础设施与平台规模化占据了大部分篇幅。
- **AI 相关议题的重心已经从「能不能跑」转到「跑得贵不贵、调度得准不准」**：推理基准测试、GPU 自动扩缩、DRA 设备管理、Slurm 桥接，都在解决资源利用率与调度粒度。
- **调度器的架构转变是全文最有分量的一句判断**：从「一个 Pod 一个节点」到「一组 Pod 一组节点」，这是 gang scheduling 与拓扑感知难以用外部扩展做好的根因。
- **可观测性方向的关键词是「基数」与「多租户」**：Cortex 1.19 面向多租户指标存储，eBay 的实践面向 span 基数，两者都在处理「数据量增长快于预算」这个共同约束。
- **供应链安全那场的形式值得学习**：不靠扫描器结论，而是演示「所有检查都通过但依然被攻破」，才能让人真正理解为什么要在每一步验证来源。
- **LTS 的争议没有结论**：范围该偏向安全修复还是稳定性、升级路径怎么管、依赖如何对齐，报告只提出了问题，这也是平台团队需要自己表态的地方。
