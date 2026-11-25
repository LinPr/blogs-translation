# Observability Day：社区在 KubeCon + CloudNativeCon North America 2026 上聚到一起

> 原文标题：Observability Day: Where the community comes together at KubeCon + CloudNativeCon North America 2026
> 原文链接：https://www.cncf.io/blog/2026/09/24/observability-day-where-the-community-comes-together-at-kubecon-cloudnativecon-north-america-2026/
> 发布日期：2026-09-24
> 原文作者：Austin Parker、Iris Dyrmishi、Eduardo Silva Pereira、Juraci Paixão Kröhling

---

## 核心要点

- Observability Day 将于 **2026 年 11 月 9 日**在犹他州盐湖城举办，作为 KubeCon + CloudNativeCon North America 2026 的 CNCF 主办 co-located 活动之一。
- 它的源流是 2022 年瓦伦西亚 KubeCon + CloudNativeCon Europe 上的 FluentCon，同年晚些时候的 Open Observability Day 把 Jaeger、Fluentd、Thanos、Prometheus、OpenTelemetry 的社区并了进来。
- 定位是**厂商中立、跨项目**：不围绕单一项目，而是看插桩、遥测流水线、存储、关联与运维在现代云原生环境里如何拼在一起。
- 2026 议程覆盖项目内幕、跨项目架构、让遥测既可用又付得起的数据工程，以及 AI/agent 可观测性、eBPF 插桩、CI/CD 与平台遥测等新兴方向。
- 参与项目包括 Prometheus、Fluentd 与 Fluent Bit、OpenTelemetry、Jaeger、Thanos、Cortex、Perses、Pixie、Kepler、Inspektor Gadget 等。
- OpenTelemetry 于 2026 年 5 月在 CNCF 毕业，是这场活动所处阶段的重要背景。

## 导读

这是一篇活动预告，回答的是「11 月 9 日这场 Observability Day 是什么、为什么值得单独留一天、以及什么人该来」。文章先交代谱系：从 FluentCon 到 Open Observability Day 再到 Observability Day，说明它为什么天然是跨项目而非单项目的。随后给出 2026 年议程的覆盖范围，并解释了「可观测性 + Cloud Native AI」这条越来越重要的主线。最后落到参会者能带走什么、以及谁最该来。如果你正在决定要不要为它多买一天 All-Access Pass，这篇是决策依据。

---

[Observability Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/observability-day/) 将于 2026 年 11 月 9 日在犹他州盐湖城重回 KubeCon + CloudNativeCon North America，把 CNCF 可观测性社区各地的维护者、运维人员和最终用户聚到一起。

可观测性已经来到一个重要的转折点。OpenTelemetry 于 2026 年 5 月在 CNCF 毕业，既有项目持续演进，各团队正在把这些技术应用到新的挑战上，包括 AI 工作负载、遥测成本、规模和数据质量。Observability Day 提供一个厂商中立的地方，让维护者和实践者比较各自的方案，并了解更大的生态正在如何回应。

## 从 FluentCon 到 Observability Day

Observability Day 的根可以追到 FluentCon——它首次作为 co-located 活动举办是在 2022 年西班牙瓦伦西亚的 KubeCon + CloudNativeCon Europe，面向 Fluentd 与 Fluent Bit 社区。同年晚些时候，KubeCon + CloudNativeCon North America 上的 Open Observability Day 把这场聚会扩展到包含 Jaeger、Fluentd、Thanos、Prometheus 和 OpenTelemetry 等项目的维护者与社区成员，为 Observability Day 打下了基础。

云原生可观测性本就已经有很强的单项目社区，但存在一个机会：创建一个共享的论坛，让这些社区——以及在生产环境里把这些项目组合起来用的实践者——能够互相学习。

活动从那个机会生长出来，围绕互操作性、真实的运维挑战，以及开源可观测性整体的方向，把维护者、运维人员、平台团队和最终用户连接起来。

> 💡 **译注**：为什么「跨项目」这件事值得单独办一天？因为生产环境里的可观测性几乎从不是单项目的：trace 在 OpenTelemetry 里产生、落到 Jaeger 或 Tempo，metric 进 Prometheus 或 Thanos，日志走 Fluent Bit 到 Loki，关联（correlation）发生在三者之间。单项目会议能讲清「我这个项目怎么做」，但讲不清「它们怎么拼起来」——而这恰恰是运维团队真正会卡住的地方。

## 为什么要有 Observability Day？

Observability Day 聚焦于厂商中立、跨项目的可观测性，而不是把讨论围绕在单一项目上。

活动把构建和维护 CNCF 可观测性项目的人，与在生产环境中运维可观测性系统的人聚到一起。这创造了空间，让人不仅审视单项技术，也审视插桩、遥测流水线、存储、关联和运维在现代云原生环境中如何相互契合。

2026 年的官方议程覆盖项目内幕、跨项目架构、让遥测既有用又可负担所需的数据工程，以及包括 AI 与 agent 可观测性、基于 eBPF 的插桩、CI/CD 与平台遥测在内的新兴领域。

对于更大的 KubeCon + CloudNativeCon 社区，Observability Day 提供了一个通过真实架构、运维经验、技术权衡和开源技术来探索这些话题的机会。

## 可以期待什么

Observability Day 于 11 月 9 日举办，是 KubeCon + CloudNativeCon North America 2026 期间 CNCF 主办的 co-located 活动之一。

议程把来自 Prometheus、Fluentd 与 Fluent Bit、OpenTelemetry、Jaeger、Thanos、Cortex、Perses、Pixie、Kepler、Inspektor Gadget 以及更广泛可观测性生态的维护者、运维人员和最终用户聚到一起。

这一天聚焦于来自经验的内容，以及在规模上观测、调试和运维云原生系统的实际现实。

参会者将有机会听到不同社区和实践者在如何应对可观测性挑战、理解技术与架构上的权衡，并与在开源可观测性生态中工作的其他人建立联系。

## 可观测性与 Cloud Native AI

毫不意外，**可观测性**是这场活动最主要的云原生主题。分会场探讨的领域包括项目内幕、生产部署、遥测流水线、成本与数据质量、基于 eBPF 的插桩，以及跨项目架构。

**Cloud Native AI** 也是一个越来越相关的主题。随着 AI 工作负载和 agent 成为云原生环境的一部分，理解它们的行为带来了新的可观测性问题，与性能、可靠性、规模和成本这些熟悉的关切并列。

Observability Day 的官方议程反映了这种演进：AI 与 agent 可观测性正是社区在探索的新兴领域之一。

## 参会者能带走什么？

参会者离开时应当带走可以应用到生产系统的实践视角与权衡，以及对开源可观测性生态各部分如何相互契合的更清晰理解。

活动提供了从真实架构和运维经验中学习的机会，包括遥测流水线、数据质量与成本、插桩、规模化的可观测性，以及 AI 与 agent 可观测性的新兴做法。

参会者还应当对 CNCF 可观测性项目之间如何互补、以及生态如何随需求变化而演进，获得更完整的图景。

## 谁应该来？

Observability Day 对站点可靠性工程师、平台工程师、开发者、负责生产系统的可观测性实践者尤其相关，也适合希望直接与用户交流知识的维护者和贡献者。

已经在规模上运维可观测性系统的实践者，可以深入架构与实现上的权衡；新来者则可以用这场活动更好地理解构成云原生可观测性生态的项目、技术和社区。

不需要特别的准备。熟悉 Kubernetes、分布式系统，以及 metrics、logs、traces 和遥测流水线的基本角色，有助于跟上更深的技术讨论。

参会者也应当提前查看最终日程，找出与自己工作最相关的分会场和讲师。

## 强化可观测性社区

Observability Day 把项目维护者、贡献者、运维人员和最终用户聚到一起，为构建开源可观测性技术的人与依赖这些技术的人之间，创造了直接反馈的机会。

通过鼓励跨越项目边界的讨论，活动给实践者一个分享生产经验的地方，帮助维护者理解自己的项目是如何被组合使用的，也给新来者发现可以参与的项目和社区的机会。

随着可观测性持续演进，这种跨项目交流尤其有价值。OpenTelemetry 的毕业、既有 CNCF 可观测性项目的持续发展，以及围绕 AI、规模、成本与数据质量的新挑战，都强化了生态内协作的重要性。

**11 月 9 日，在犹他州盐湖城，作为 KubeCon + CloudNativeCon North America 2026 的一部分，加入 Observability Day。**

[Register Now](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/?utm_source=blog&utm_medium=content&utm_campaign=45192315-KubeCon-NA-2026)

---

## 总结

- **这是一场 co-located 活动，不是主会期。** 时间固定在 11 月 9 日，需要对应的票种（All-Access Pass）才能进场，规划行程时要把它当作独立的一天。
- **它的差异化在「跨项目」。** 单项目社区会已经很多，Observability Day 的稀缺价值是让插桩、流水线、存储、关联、运维这些横切环节出现在同一议程里。
- **议程重心正在向数据工程与成本迁移。** 「让遥测既可用又可负担」被列为核心方向，说明社区关注点已从「能不能采到」转向「采得值不值」。
- **AI 与 agent 可观测性是新增变量。** 它与 eBPF 插桩、CI/CD 与平台遥测一起，构成本届区别于早期 FluentCon 时代的新内容。
- **新人也能进。** 官方明确说不需要特别准备，熟悉 Kubernetes、分布式系统与 metrics/logs/traces 的基本角色即可；但提前查最终日程是必要的。
