# 为什么 CNCF TAG 是云原生创新的核心（以及到亚特兰大 KubeCon 哪里找它们）

> 原文标题：Why CNCF TAGs are the core of cloud native innovation (and where to find them at KubeCon Atlanta)
> 原文链接：https://www.cncf.io/blog/2025/11/04/why-cncf-tags-are-the-core-of-cloud-native-innovation-and-where-to-find-them-at-kubecon-atlanta/
> 发布日期：2025-11-04

---

## 核心要点

- TAG（Technical Advisory Group）是 TOC 的延伸，职责是解决采用者遇到的问题、在项目之间对齐实践、并通过 landscape 分析找出项目组合的空白。
- CNCF 正在切换到一组重新划分的 TAG，共五个：Workloads Foundation、Operational Resilience、Infrastructure、Security and Compliance、Developer Experience。
- TAG Operational Resilience 的重心是「Day 2 运维」，覆盖可观测性、管理、排障、性能、成本效率、能效与混沌工程。
- TAG Infrastructure 覆盖数据、存储、网络（DNS、负载均衡、服务网格）、算力（含 GPU、TPU 等专用原语）、基础设施管理、边缘计算与主权。
- TAG Developer Experience 的范围包含数据库、微服务、流式、消息、AI、API 管理与内/外循环最佳实践。
- 亚特兰大有 9 场 TAG/TOC 相关议程：Maintainer Summit 3 场（11 月 10 日），Maintainer Track 与社区场次 5 场（11 月 12–13 日），另有 11 月 13 日的公开 TOC 会议。

## 导读

这是一份「治理向」的参会指南，但它顺手把 CNCF 的技术组织结构讲清楚了：TOC 定技术愿景、批项目，TAG 往下扎到具体领域，负责暴露共性问题、对齐实践、用 landscape 分析补上项目组合的缺口。文章的重点是 CNCF 正在推进的 TAG 重组——原来按技术方向切的组，被重新切成五个围绕「工作负载执行、Day 2 运维、基础设施、安全合规、开发者体验」的组。如果你关心可观测性，最需要盯的是 TAG Operational Resilience，它把可观测性、性能、成本效率、能效与混沌工程放进同一个组，等于承认这几件事在运维实践里是同一套取舍。文章后半部分是亚特兰大的日程清单，按时间排好，可以直接拿去排日历。

---

KubeCon + CloudNativeCon North America 2025 即将在亚特兰大举行。当你在为 Observability Day、Platform Engineering Day 这类 co-located 活动规划日程时，别忘了去连接那些为整个生态打基础的团队：**技术咨询组（Technical Advisory Groups，TAG）**。

如果「治理」听起来无聊，那请再想想。TAG 正是定义最佳实践、解决普遍性技术问题、塑造云原生未来的地方——真正的工作在这里发生。下面是一份快速指南：TAG 是什么、覆盖什么、以及它们在亚特兰大主办的不可错过场次！

## CNCF TAG 到底是什么？

CNCF 的核心是**技术监督委员会（Technical Oversight Committee，TOC）**，它充当技术治理机构。TOC 负责定义技术愿景、批准新项目，并在整个 CNCF 项目组合中推动通用实践。

TAG 是 TOC 的关键延伸。它们的根本目标是通过解决采用者面临的问题来支撑 CNCF 的技术愿景。它们的工作包括：

1. **强化项目生态：** 确保项目同时满足最终用户与贡献者的需求。

2. **充当桥梁：** 把项目之间的共性问题暴露出来，并推动达成一致。

3. **识别缺口：** 通过 landscape 分析找出 CNCF 项目组合中缺失的领域，并吸引新项目来填补。

4. **提供专业能力：** 依据 TAG 章程，为特定云原生领域中的项目与项目采用者提供技术指导。

简言之，TAG 是聚焦特定领域的集体技术专家，负责让我们快速演进的生态保持健壮、一致且好用。

下图示意 TOC 与新 TAG 之间的分工关系：

{{< figure src="/images/posts/cncf/1343-why-cncf-tags-are-the-core-of-cloud-native-innovation-and-where-to-find-them-at-kubecon-atlanta/01-tags.svg"
    caption="TOC 负责愿景与决策，五个 TAG 按领域承接落地：发现问题、对齐实践、补上 landscape 缺口。" >}}

> 💡 **译注**：为什么 CNCF 要专门设一层 TAG，而不是让 TOC 直接管？因为 TOC 的职责是「决定什么进 CNCF」和「方向往哪走」，属于决策层；但一个项目合进来之后，它在自己领域里该遵循什么实践、和其他项目怎么配合，这类问题量大且专业，决策层没有带宽处理。TAG 的作用就是把这类「领域内的共识生产」外包出去，TOC 只接收结论。所以你看到一个项目被 accept 只是起点，它后续要过的评审、要补的文档、要澄清的边界，多半发生在 TAG 里。

## 认识新的 CNCF 技术咨询组

CNCF 正在过渡到一组经过重新梳理的 TAG，以便更好地应对云原生开发与运维的关键领域。以下是其中一些新组，以及它们覆盖的有意思的技术地盘：

|  |  |
| --- | --- |
| **TAG** | **使命与重点领域** |
| **TAG Workloads Foundation** | 这个组聚焦应用执行的核心组件。其使命是推进基础云原生工作负载执行环境及其生命周期管理的实践与标准。覆盖范围包括：**容器、虚拟机、Serverless、WebAssembly（Wasm）、运行时、调度、编排与 CI/CD**。 |
| **TAG Operational Resilience** | 这个组重点放在 **「Day 2 运维」**——即部署之后的那段时间。它定义构建、运营、采用和管理具备韧性与效率的云原生系统的最佳实践。核心议题包括**可观测性、管理、排障、性能、成本效率、能效与混沌工程**。 |
| **TAG Infrastructure** | 只要它跑在你的应用下面，就归这个组管。其使命是推进与**核心云原生基础设施**相关的实践。重点领域包括**数据、存储、网络**（DNS、负载均衡、服务网格）、**算力**（含 GPU、TPU 这类专用原语）、**基础设施管理、边缘计算与主权**。 |
| **TAG Security and Compliance** | 这个组协助 TOC 确保云原生系统的安全。它们聚焦安全卫生、Policy-as-code、审计、威胁建模与安全的软件供应链。它们还就遵循监管框架提供指导，例如欧盟的《网络韧性法案》（Cyber Resilience Act）。 |
| **TAG Developer Experience（DevEx）** | 这个组旨在改善**开发者的端到端体验**。它们关注让构建、测试、部署和维护云原生应用变得更容易。范围包括**数据库、微服务、流式、消息、AI、API 管理、可用性，以及内循环/外循环最佳实践**。 |

> 💡 **译注**：这次重组最值得注意的信号是 **TAG Operational Resilience 明确把「可观测性」和「成本效率、能效」放在同一个组**。这不是随便拼的——在真实的 Day 2 场景里，可观测性数据的量本身就是成本项，采样率、留存期、标签基数的每一个决定都是成本与可见性的权衡。把它们放进同一个组，意味着 CNCF 希望这些取舍在 TAG 层面被一起讨论，而不是由可观测性组和成本组各自给出互相矛盾的建议。

## 在亚特兰大 KubeCon 现场看 TAG 和 TOC！

Maintainer Summit 场次（11 月 10 日，星期一）：以下场次属于 Maintainer Summit（通常在第一天的 11 月 10 日举行），对现任和有志于成为项目贡献者的人很关键：

|  |  |  |
| --- | --- | --- |
| **时间** | **场次标题** | **讲者** |
| **11:30am – 12:05pm** | Shaping the Future of Developer Experience: How TAG DevEx Supports CNCF Projects and Developers | Daniel Oh、Kevin Dubois、Mauricio Salatino、Julien Semaan、Mona Borham |
| **1:35pm – 2:10pm** | Pathways, Not Roadblocks: TAG-Led Guardrails for Sustainable, High-Impact Contribution | Dylan Page、Marina Moore |
| **2:15pm – 2:50pm** | Technical Leadership Coaching | Emily Fox、Karena Angell、Davanum Srinivas（「DIMS」），另有讲者待公布 |

想参与进来，或者只是想多了解这些组正在推进的战略方向？TAG 与 TOC 在亚特兰大 KubeCon（2025 年 11 月 10–13 日）主办了若干关键场次。
把下面这些 Maintainer Track 与社区演讲记进日历：

|  |  |  |  |
| --- | --- | --- | --- |
| **时间** | **场次标题** | **讲者** | **类别** |
| **2:30pm – 3:00pm** | Introducing TAG Workloads Foundation: Advancing the Core of Cloud Native Execution | Yuan Tang、Paco Xu、Marlow Weston、Rajas Kakodkar、Stephen Rust | Maintainer Track (M) |
| **5:00pm – 5:30pm** | A Parallel World: Understanding CNCF’s TOC, TAGs, and TCGs | Eddie Knight | Maintainer Track (M) |

**11 月 12 日，星期三**

|  |  |  |  |
| --- | --- | --- | --- |
| **时间** | **场次标题** | **讲者** | **类别** |
| 3:00pm – 3:30pm | Public End User Technical Advisory Board (TAB) Town Hall | TAB 成员 | Cloud Native Experience (C) |
| 4:45pm – 5:15pm | Introduction To TAG Infrastructure | Dylan Page、Kashif Khan | Maintainer Track (M) |
| 5:30pm – 6:00pm | Building Resilient Cloud Native Infrastructure in the Second Decade – TAG Operational Resilience | Rafael Brito、Mario Fahlandt、Saiyam Pathak、Alolita Sharma、Nabarun Pal | Maintainer Track (M) |
| 5:30pm – 6:00pm | MUST/SHOULD/MAY – A Tour of TAG Security and Compliance Project Services | Evan Anderson、Brandt Keller | Maintainer Track (M) |

**11 月 13 日，星期四**

|  |  |  |  |
| --- | --- | --- | --- |
| **时间** | **场次标题** | **讲者** | **类别** |
| 11:45am – 12:15pm | Public Technical Oversight Committee (TOC) Meeting | 由 Chris Aniszczyk（CNCF CTO）主持 | Cloud Native Experience (C) |

## 在技术路线图上找到你的位置

TAG 是你推动技术创新、定义标准、并与云原生世界最深的领域专家协作的机会。如果你在意让云原生更具韧性、更安全，或者对每个人都更好用，来看看这些场次，找到你能贡献的方式！

我们期待在亚特兰大见到你！

---

## 总结

1. **TAG 是「共识生产」层，不是决策层。** TOC 决定方向和项目准入，TAG 负责在具体领域里把实践、评审和边界澄清出来，项目被 accept 只是起点。
2. **重组后的五个 TAG 是按「生命周期阶段」而不是「技术栈」切的。** Workloads Foundation 管执行环境，Operational Resilience 管部署之后，Infrastructure 管底下那层——这条线比原来按技术方向划分更贴近真实运维路径。
3. **可观测性被归到 Operational Resilience，与性能、成本、能效同组。** 这个归类本身就是结论：可观测性的取舍是运维经济性问题，不只是数据采集问题。
4. **对贡献者最实用的两场是 Maintainer Summit 的 11:30 与 1:35 场次。** 前者讲 TAG DevEx 怎么支持项目和开发者，后者讲 TAG 如何用「护栏」而不是「路障」来维持高影响力贡献。
5. **想去现场提问就盯 11 月 13 日的公开 TOC 会议。** 这是唯一一场 TOC 全员对外开放的场次，由 Chris Aniszczyk 主持。
