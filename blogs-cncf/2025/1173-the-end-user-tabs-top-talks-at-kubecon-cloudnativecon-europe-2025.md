# CNCF 最终用户 TAB 推荐的 KubeCon + CloudNativeCon Europe 2025 必看议题

> 原文标题：The End User TAB's top talks at KubeCon + CloudNativeCon Europe 2025
> 原文链接：https://www.cncf.io/blog/2025/03/31/the-end-user-tabs-top-talks-at-kubecon-cloudnativecon-europe-2025/
> 发布日期：2025-03-31

---

## 核心要点

- 这是 CNCF 最终用户技术咨询委员会（End User TAB）四位成员 Ahmed Bebars、Alolita Sharma、Kenta Tada、Ricardo Rocha 的私人片单，一共点名 13 场议题，按人选而非按主题组织。
- 观测性话题占了将近一半：Perses 项目更新、eBay 的 AI 观测性 explainer、Apple 的首日异常检测、eBPF+OTel 自动采集 exemplar、以及跨厂商的通用查询语言（QLS）工作。
- 两份「超大规模」案例被同时推荐：LinkedIn 的裸金属 Kubernetes 计算平台，以及 Fastly 的 Artur Bergman 讲最高规模运维系统的架构经验。
- Apple 与 Netflix 的工程师正在推动 Observability TAG 的 QLS 工作组，计划在 2025 年定稿一份语义查询语言规范，并倾向于以 SQL 为基础。
- 两条 eBPF 议题构成互补：bpftime 把 eBPF 运行时搬进用户态，Grafana 的方案则用 eBPF 做 L3–L7 的非侵入式网络监控并关联 Kubernetes 元数据。
- LEGO 的议题直指一个常见失败模式：如何避免「50 个平庸的 Kubernetes 实现」。

## 导读

这份片单的独特价值在于推荐人全部来自「最终用户」——即真正在自家机房里跑这些项目的公司，而不是卖产品的厂商。因此 13 场议题的挑选标准不是「技术上多先进」，而是「我们踩过的坑你也会踩」。观测性之所以占了一半，恰恰因为它是最终用户规模上来之后最先崩掉的地方：指标、链路、日志、profile 各有一套查询语言，靠人脑做关联。QLS 工作组、exemplar 自动注入、Perses 统一 UI 这三件事，分别对应查询层、数据层与展示层的收敛。

---

如果你要参加即将在伦敦举办的 KubeCon + CloudNativeCon Europe 2025，可以看看 [**CNCF 最终用户技术咨询委员会（End User TAB）**](https://www.cncf.io/people/end-user-technical-advisory-board/) 成员给出的推荐议题清单！🙂

**Ahmed Bebars：**

KubeCon + CloudNativeCon Europe 2025 的议题丰富且吸引人，想只挑几场来听真的很难。尽管如此，我认为下面这两场是「必须」：

[**From Metal To Apps: LinkedIn's Kubernetes-based Compute Platform – Ahmet Alp Balkan & Ronak Nathani, LinkedIn**](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)

我为什么感兴趣：

LinkedIn 必须让「裸金属」服务器成为应用的计算平台；而集成是灵活性的关键。Ahmet Alp Balkan 和 Ronak Nathani 会讲他们如何在如此巨大的规模下解决租户隔离、韧性与开发者易用性这三大挑战——对理解大规模基础设施转型来说，这些经验至关重要。

[**Lessons Learned From Architecting the Highest-scale Operational Systems in the World – Artur Bergman, Fastly**](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)

我为什么感兴趣：

世界上一些最大的系统里藏着大量知识，而 Artur Bergman 正是管理它们的人。他对「以韧性和恢复为中心」的系统的细节关注——尤其是那些旨在阻止级联故障、实现快速恢复的设计——在构建健壮、可扩展系统时非常重要。

对于想弄清如何构建和管理大规模、有韧性基础设施的人来说，这两场议题无可替代，因为它们高度聚焦于规模化运行时那些看似直白的挑战及其解法。

**Alolita Sharma：**

每一届 KubeCon + CloudNativeCon 都有很多出色的议题。今年进入我必听名单的有：

[***Town Hall Panel Discussion: End User Technical Advisory Board (TAB) Town Hall***](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)

为什么？来见见 CNCF 的最终用户 TAB！了解 TAB 在参考架构、项目健康度与反馈方面的工作。也可以借这个机会提问：最终用户可以在哪些方面、以何种方式参与进来。

[***Project Lightning Talk: Perses Update – Augustin Husson, Maintainer***](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)

为什么？Perses 这个项目有潜力改变当前开源观测性的格局——它在开发一套新的、统一的 UI 框架，开箱即用地呈现观测性分析仪表盘与结果。这场演讲会聚焦项目进展、特性与路线图，对希望观测性界面有云原生选项的最终用户来说至关重要。

[***Keynote: AI Enabled Observability Explainers – We Actually Did Something With AI! – Vijay Samuel, Principal MTS, Architect, eBay***](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)

为什么？AI/ML 正在更深入地介入遥测数据分析与大规模系统理解。eBay 作为构建云原生观测性方案的最终用户，会讲他们如何用 AI 算法理解自己的遥测指标、链路与日志，从而做出更可预测、更准确的 AI 驱动观测性。

[***Session: First Day Foresight: Anomaly Detection for Observability – Prashant Gupta & Kruthika Prasanna Simha, Apple***](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)

为什么？这场最终用户演讲深入探讨用预训练 ML 模型做「第一天」异常检测的收益。做法是用轻量、无监督的预训练模型，并借助 Kubeflow 这类云原生工具做模型微调。

[***Session: An Exemplary Path: Leveraging EBPFs and OpenTelemetry To Auto-instrument for Exemplars – Charlie Le & Kruthika Prasanna Simha, Apple***](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)

为什么？另一场有意思的最终用户演讲，探讨如何以自动化方式有效利用 exemplar——通过 OpenTelemetry 采集 eBPF 数据，并把应用侧与内核侧遥测关联起来，从而理解系统性能。

[***Session: Designing a Common Query Language for Observability Data – Alolita Sharma, Apple; Pereira Braga, Google; Chris Larsen, Netflix***](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)

统一查询语言是减少应用开发者和最终用户查询、分析观测性数据时重复劳动的关键。一种通用查询语言可以同时利用指标、链路、profile、事件、日志等各类观测性数据，从而支撑关联分析、趋势分析与 AI 应用的端到端观测性。来自 Netflix 和 Apple 的最终用户一直在推动 Observability TAG 的 QLS 工作组，目标是在 2025 年定义并定稿一份语义查询语言规范；他们建议以 SQL 作为基础，并在语法上继续实验。这场演讲会探讨简洁性、表达力与性能之间的权衡。这种面向端到端分析的查询语言收敛，有望提升 SRE 与应用开发者的可靠性与运维效率。这可能对所有最终用户都是双赢。

> 💡 **译注**：为什么最终用户这么在意「统一查询语言」？因为多套查询语言带来的成本不在学习曲线，而在**关联分析时的人肉 JOIN**：你要确认一个慢请求，得先用 PromQL 找指标异常、再切到 TraceQL 捞链路、再写 LogQL 找对应日志、最后可能还要一段 pprof 查询看热点。四套语法、四个数据模型、四次时间窗口对齐，全部由人完成，且无法沉淀成可复用的看板。QLS（Query Language Standard）要做的就是把这件事下沉到查询引擎：一次查询跨信号、返回可关联的结果集。选择 SQL 作为基础，赌的是生态里工具链、优化器、人才储备都更成熟，代价是要为时序/追踪这类非关系型语义做扩展。

**Kenta Tada：**

KubeCon + CloudNativeCon Europe 2025 有很多出色的议题，覆盖云原生落地中的关键挑战与创新。随着组织持续扩大云基础设施规模，高效的观测性与可扩展性对维持性能与可靠性变得愈发关键。我想特别点出两场对最终用户组织有实际参考价值的 eBPF 议题：一场关于增强用户态可扩展性，另一场关于在不改基础设施的前提下获得深度网络可见性。

[***Session: eBPF and Wasm: Unifying Userspace Extensions With Bpftime – Yusheng Zheng, eunomia-bpf***](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)

我为什么感兴趣：

当最终用户组织想要扩展和定制自己的云原生环境时，eBPF 和 Wasm 都提供了有吸引力的方案——eBPF 做内核层优化，Wasm 做用户态沙箱。但当用户态扩展需要与宿主应用深度交互时，两者都会遇到挑战。Yusheng Zheng 这场演讲介绍的 bpftime 是一个新框架，它把 eBPF 的能力延伸到用户态，而不必承担 Wasm 沙箱的开销。如果你的组织正在寻找一种高性能、安全的方式，用 uprobe 和 XDP 在用户态 eBPF 运行时里扩展应用，别错过这场。

[***Session: Using eBPF for Non-invasive, Performant, Instant Network Monitoring – Mario Macías & Marc Tudurí, Grafana***](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)

我为什么感兴趣：

对最终用户组织来说，在不干扰现有基础设施的前提下获得网络可见性是个大挑战。Grafana 的 Mario Macías 和 Marc Tudurí 这场演讲展示 eBPF 如何在不改动基础设施的情况下，实现跨 L3 到 L7 的轻量、非侵入式网络监控。他们的做法把底层网络遥测与 Kubernetes 元数据结合起来，为服务间通信与流量模式提供可执行的洞察。如果你的组织希望在把开销压到最低的同时提升观测性，这场强烈推荐！

**Ricardo Rocha：**

KubeCon + CloudNativeCon 在规模和品质上一直在线。伦敦这场仍会高度重视最终用户，有大量议题报告各类用例的经验与最佳实践。这些通常是我最喜欢的议题，其次是不同厂商、不同组织的社区成员聚在一起攻克难题的那些。很难选，但下面各举一例。

[**Session: Kubernetes WG Device Management – GPUs, TPUs, NICs and More With DRA – Kevin Klues, NVIDIA & Patrick Ohly, Intel**](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)

我为什么感兴趣：

热度与需求依然强劲，AI 及其他负载对加速器的使用持续增长。但放眼更长期，这些新计算方式要在规模上取得成功，就必须更高效、更可持续地使用这些昂贵的资源。DRA 这项工作展示了社区如何汇聚起来协同工作，交付那些能让我们在未来成功的能力。本届 KubeCon 还有好几场关于动态资源分配（Dynamic Resource Allocation，DRA）的议题，包括来自我所在组织的一些。

[**Session: The Bricks That Make Us – How the LEGO Group Avoids 50 Mediocre Kubernetes Implementations – Thomas Øther Rasmussen & Paul Farver, The LEGO Group**](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)

我为什么感兴趣：

作为超级乐高迷，我在社区里绝不是一个人。听 LEGO 集团在扩展平台与团队时遇到的挑战，会是一场既有意思又有收获的议题，各个领域的最终用户都能从中借鉴。讲者也很出色，这场不该错过。

如果你还没注册，现在还有充足时间现场听这些议题——以及更多其他议题。另外，也欢迎来 [2025 年 4 月 4 日周五的 TAB 专场](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/) 打个招呼、见见我们。到时候见！

---

## 总结

- **片单的组织方式是「按人」而不是「按主题」**，这恰好暴露了 TAB 成员的关注点分布：Ahmed Bebars 盯超大规模基础设施、Alolita Sharma 盯观测性、Kenta Tada 盯 eBPF 的可扩展性和网络可见性、Ricardo Rocha 盯加速器调度与平台治理。想从这份片单里学到东西，先看是谁推荐的。
- **观测性的三个收敛方向都在这场会议里有对应议题**：查询层是 QLS 的通用查询语言，数据层是 eBPF + OTel 的 exemplar 自动注入，展示层是 Perses 的统一 UI。这三件事解决的是同一个问题的三个切面——信号割裂导致关联分析必须靠人。
- **「第一天异常检测」这个提法值得注意**。它指的是系统刚上线、还没有历史基线时如何发现异常，这时无监督预训练模型比基于历史数据的阈值规则更实用，Kubeflow 在其中承担的是微调而非训练的角色。
- **DRA 是长期议题而非热点议题**。推荐语里强调的是「昂贵资源的可持续使用」，意思是 GPU/TPU/NIC 的调度粒度如果还停留在整卡分配，规模上去之后利用率就是硬伤。
- **LEGO 那场是反面教材式的经验**。50 个平庸的 Kubernetes 实现这个说法指向组织层面的失败模式：平台团队各自为政，每个业务线都自建一套，最后既没有规模效应也难以统一治理。
