# CNCF Maintainer Summit 日程公布：2025 年 3 月 31 日，伦敦

> 原文标题：Explore the CNCF Maintainer Summit Schedule at KubeCon + CloudNativeCon Europe 2025
> 原文链接：https://www.cncf.io/blog/2025/02/20/explore-the-cncf-maintainer-summit-schedule-at-kubecon-cloudnativecon-europe-2025/
> 发布日期：2025-02-20

---

## 核心要点

- CNCF Maintainer Summit 定于 **2025 年 3 月 31 日**在伦敦举行，即 KubeCon + CloudNativeCon Europe 2025 开幕前的那个周一，日程已经在 `maintainersummiteu2025.sched.com` 上线。
- 这是该峰会**首次在欧洲举办**，也是 CNCF 首次为 Sandbox、Incubating、Graduated 三个层级的项目**同时**投入资源。
- 参会资格是封闭的：只限 Sandbox 项目 Maintainer、Incubating / Graduated 项目 Org Member、CNCF TOC 成员、CNCF TAG Chair、Technical Lead 与 Working Group Lead，且必须**已注册** KubeCon + CloudNativeCon Europe 2025。
- 议程结构为「TOC 主题演讲 + 五条 track」：CI/CD / Distribution、Growing Contributors、Kubernetes、Open Submission，以及 Project Meetings / Unconference / Workshops 三种自由形式。
- 已确认派员参与的项目包括 Kubernetes、OpenTelemetry、Fluentd、Istio、Karmada；示例议题覆盖 TAG 的下一个十年规划、Kubelet 探针重设计、OpenTelemetry Collector 的兼容性经验。
- 峰会定位是**跨项目面对面解决共性问题**，而不是又一个听讲的技术大会——这也是它不对外开放报名的原因。

## 导读

KubeCon 的会前一天往往被各类 co-located event 占满，Maintainer Summit 是其中最「不对公众开放」的一个：它只服务于项目维护者与贡献者，目标是让不同项目的人坐下来对齐流程、讨论跨项目的共性难题。这篇文章的核心信息量有三层——时间地点（3 月 31 日、伦敦、KubeCon 前周一）、准入门槛（五类身份 + 已注册 KubeCon）、议程骨架（TOC 开场 + 五条 track + 自由讨论形式）。文中给出的示例议题能反推出这场峰会真正关心什么：TAG 体系如何支撑云原生的下一个十年、组件级 API 变更如何不破坏用户、以及如何「维护维护者」本身。如果你不在维护者名单里，这篇文章的价值在于了解上游社区当下的议程焦点，而不是报名入口。

---

[日程](https://maintainersummiteu2025.sched.com/)已经上线：CNCF Maintainer Summit 将于 2025 年 3 月 31 日在伦敦举行。

CNCF Maintainer Summit 安排在 KubeCon + CloudNativeCon Europe 2025 之前的那个周一，是专属于「项目背后那些人」的闭门活动——让维护者们面对面聚在一起协作，并庆祝这些让「云原生」得以成立的项目。这一天的线下活动聚焦三件事：分享最佳实践、深入贡献流程、解决跨项目的共性问题，从而让我们这个维护者社区更壮大。

Maintainer Summit 为什么特别？这是 CNCF **首次在欧洲**为 Sandbox、Incubating、Graduated 全部层级的项目统一投入资源，把本就浓厚的协作文化承接起来，并创造机会让维护者跨生态、面对面地就共同的挑战与特性一起工作。更广泛的云原生生态也会从中受益：维护者协同工作，最终带来的是 CNCF 项目更顺畅的落地。同时，这也是一个只面向维护者与贡献者的活动——让他们为自己解决硬问题，并改进自己在开源社区里的持续工作。

CNCF Maintainer Summit 的参会资格限定为：Sandbox 项目 Maintainer、Incubating 项目 Org Member、Graduated 项目 Org Member、CNCF TOC 成员，以及 CNCF TAG Chair、Technical Lead 和 Working Group Lead。此外，你还需要**已经注册** [KubeCon + CloudNativeCon Europe 2025](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/?utm_source=google&utm_medium=paid-search&utm_campaign=kubecon-eu-2025&utm_term=events-kubecon-europe-2025-cncf-kubeconeu&utm_content=events-kubecon-europe-2025-cncf-kubeconeu-rsa-eventregpage&gad_source=1&gbraid=0AAAAAD2R-lo0CqXuu3qzIT1Db00YJgCNj&gclid=Cj0KCQiAwOe8BhCCARIsAGKeD57bvFVgzyaowjTK7Ll2u-14gniy2v5yCvj5fnXtNymQ2gIbG8gUHLUaAlcNEALw_wcB#kubecon-cloudnativecon-only-rates)。这个活动只面向 CNCF 维护者与贡献者社区。

> 💡 **译注**：为什么必须「先注册 KubeCon」才能参加？因为 Maintainer Summit 是 KubeCon 的 co-located event，场地、badge、安检都在 KubeCon 的体系内——会前一天场馆已经按 KubeCon 的注册名单放行，没有 KubeCon badge 就进不了会场。这也是为什么这类前置活动从不单独售票：它们的准入逻辑是「已是生态内的人」，而不是「愿意付钱的人」。反过来说，如果你是某个 Sandbox 项目的新晋 maintainer，最容易的参与路径是先确认自己在项目 org 里的成员身份，再走 KubeCon 注册。

**可以期待什么**

Maintainer Summit 以一场介绍 Technical Oversight Committee 的主题演讲开场，随后可以从几条 track 中选择：CI/CD / Distribution、Growing Contributors、Kubernetes、Open Submission，或者看看自己是否愿意参与 Project Meetings、Unconference 环节和 Workshops。

我们已经很高兴看到多个项目派员参与：Kubernetes、OpenTelemetry、Fluentd、Istio、Karmada 等等。你会到场代表你的项目吗？

以下是当天内容的一个样本：

- [CNCF 的各个 TAG 如何为云原生的下一个十年做准备](https://maintainersummiteu2025.sched.com/event/1uSN7/cncf-technical-advisory-groups-preparing-for-the-next-10-years-in-cloud-native-karena-angell-red-hat-cncf-toc)（Karena Angell，Red Hat / CNCF TOC）
- [重新设计 Kubelet 探针](https://maintainersummiteu2025.sched.com/event/1tj91/redesigning-kubelet-probes-surya-seetharaman-dan-winship-red-hat)（Surya Seetharaman、Dan Winship，Red Hat）
- [维护「维护者」](https://maintainersummiteu2025.sched.com/event/1uSNJ/maintaining-the-maintainers-phil-estes-aws)（Phil Estes，AWS）
- [避免在项目里引入破坏性变更：来自 OpenTelemetry Collector 的经验](https://maintainersummiteu2025.sched.com/event/1uSNY/avoiding-breaking-changes-in-your-project-lessons-from-the-opentelemetry-collector-pablo-baeyens-datadog-evan-bradley-dynatrace)（Pablo Baeyens，Datadog；Evan Bradley，Dynatrace）
- [一份关于影响力与意图的不完美指南](https://maintainersummiteu2025.sched.com/event/1uSNt/an-imperfect-guide-to-impact-and-intent-hilliary-lipsig-red-hat-danielle-lancashire-fermyon-xander-grzywinski-independent-ana-margarita-medina-upbound-jeremy-rickard-microsoft)（Hilliany Lipsig，Red Hat；Danielle Lancashire，Fermyon；Xander Grzywinski，Independent；Ana Margarita Medina，Upbound；Jeremy Rickard，Microsoft）
- [用 Kind 测试 Kubernetes 极限的技术与洞察](https://maintainersummiteu2025.sched.com/event/1uSO2/techniques-and-insights-to-test-kubernetes-limits-with-kind-antonio-ojea-google)（Antonio Ojea，Google）

[查看完整日程](https://maintainersummiteu2025.sched.com/)，另外别忘了[注册 KubeCon + CloudNativeCon Europe 2025](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/?utm_source=google&utm_medium=paid-search&utm_campaign=kubecon-eu-2025&utm_term=events-kubecon-europe-2025-cncf-kubeconeu&utm_content=events-kubecon-europe-2025-cncf-kubeconeu-rsa-eventregpage&gad_source=1&gbraid=0AAAAAD2R-lo0CqXuu3qzIT1Db00YJgCNj&gclid=Cj0KCQiAwOe8BhCCARIsAGKeD57bvFVgzyaowjTK7Ll2u-14gniy2v5yCvj5fnXtNymQ2gIbG8gUHLUaAlcNEALw_wcB#kubecon-cloudnativecon-only-rates)。

## 总结

- **时间与地点**：2025 年 3 月 31 日，伦敦，KubeCon + CloudNativeCon Europe 2025 开幕前的周一；这是该峰会第一次落地欧洲。
- **准入门槛是硬约束**：五类身份（Sandbox Maintainer、Incubating / Graduated Org Member、TOC、TAG Chair / TL / WG Lead）外加已注册 KubeCon，缺一不可——它不是公开报名的技术大会。
- **议程重心在「跨项目」而非「单项目」**：TOC 开场讲治理与下一个十年，五条 track 里 CI/CD / Distribution 与 Growing Contributors 明显是横向议题，Project Meetings / Unconference 则留给具体项目自组织。
- **示例议题透露了当下痛点**：Kubelet 探针重设计、Collector 的破坏性变更经验、维护者的可持续性，分别对应 API 稳定性、兼容性治理和人力枯竭三个老问题。
- **它对生态的外溢价值**：维护者面对面解决的是「无缝采用」路上的摩擦，普通用户即使不参会，也能通过各项目的后续 changelog 与 KEP / OTEP 感知到结果。

一句话概括：这是一场只对维护者开放的闭门协作日，日程本身比任何宣传都更能说明上游社区当前在焦虑什么。
