# 2025 年 CNCF 项目活跃度揭示了云原生的哪些未来走向

> 原文标题：What CNCF Project Velocity in 2025 Reveals About Cloud Native’s Future
> 原文链接：https://www.cncf.io/blog/2026/02/09/what-cncf-project-velocity-in-2025-reveals-about-cloud-natives-future/
> 发布日期：2026-02-09

---

## 核心要点

- **Kubernetes** 依旧拥有生态内最大的贡献者基数，持续充当企业现代基础设施的底座，并正在向「AI 背后的操作系统」演进。
- **Backstage** 的贡献量相比 2024 年翻了一倍以上，凭借对开发者体验的聚焦，成为开源 IDP（内部开发者平台）的事实标准。
- **OpenTelemetry** commits 增长 39%，贡献者从 1,301 人增至 1,756 人（+35%），已跃居 CNCF 第二大项目。
- 2025 年的关键交叉点是 AI 负载：Kubernetes 与 Kubeflow 正被用作训练与推理系统的底座。
- CNCF 已推出 **Kubernetes AI Conformance Program**，配合 DRA（Dynamic Resource Allocation）的推进，为可移植 AI 在开放基础设施上运行铺路。

## 导读

CNCF 衡量项目健康度的方式十年未变：不看宣传，只看 commit 频率、贡献者增长、社区规模与真实部署形态。这篇文章基于 2025 年的 Velocity 报告数据，把「谁在变快、谁在变慢」摆到台面上，并解释这些数字为什么值得关心。作者 Chris Aniszczyk 给出的三个主角是 Kubernetes、Backstage 和 OpenTelemetry，而贯穿其中的暗线是 AI 负载对云原生技术栈的重塑。读完你会知道：哪些项目在积累长期势能，以及「可持续」为什么比「流行」更值得下注。

---

进入 CNCF 的第十年，有一件事始终没变：我们依然依赖真实信号——开源贡献、真实部署、社区活力——来判断方向。云原生如今已是「看不见的基础设施」，安静地支撑着我们的日常生活。而观察项目活跃度的节奏，就等于拿到前排座位，看清各团队正在如何构建未来。

我们会深挖 commit 频率、贡献者增长、社区扩张与部署模式这些信号，勾勒出动能正在哪里积聚，并理解它为什么重要。这些信号提供了一种透明的方式，用来识别哪些技术和实践真正获得了牵引力。关键不在于「什么最流行」，而在于「什么可持续」、「什么在解决真实问题」、「什么可能塑造云原生的下一阶段」。

*2025 年 CNCF 项目活跃度与增长趋势可视化，展示云原生技术的发展态势。*

*\*注意：我们用气泡图展示三个维度的数据：commits、authors 与 comments/pull requests，并绘制在双对数（log-log）坐标系上，以便在跨度极大的量级间横向比较。*

- *气泡面积与作者数量成正比*
- *y 轴是该项目的 pull request 与 issue 总数*
- *x 轴是 commit 数量*

### 项目活跃度：关键结论

以下是 2025 年数据中最值得注意的几点：

- **Kubernetes** 继续领跑整个生态，拥有最大的贡献者基数。这种持续的活跃度，进一步巩固了它作为企业现代基础设施底座的角色。Kubernetes 在既有成功之上继续演进，正在成为支撑 AI 的关键操作系统。
- **Backstage** 的贡献量自 2024 年以来增长超过一倍。得益于对开发者体验的专注，它已成为领先的开源 IDP，在平台工程的兴起中扮演基础性角色。随着越来越多组织把内部平台列为提升开发者生产力与一致性的优先事项，Backstage 正在成为首选方案。
- **OpenTelemetry** 的势能非常明显：commits 增长 39%，贡献者基数在一年内从 1,301 人增长到 1,756 人，增幅 35%。作为目前 CNCF 第二大项目，它清楚地说明：实时可观测性已经成为团队构建、运行和扩展系统的必备能力。

更令人兴奋的是，这些趋势中有多少与 AI 负载的崛起相交。Kubernetes 和 Kubeflow 这类项目，正越来越频繁地被用作训练与推理系统的底座。随着 [Kubernetes AI Conformance Program](https://www.cncf.io/announcements/2025/11/11/cncf-launches-certified-kubernetes-ai-conformance-program-to-standardize-ai-workloads-on-kubernetes/) 的启动，以及 [DRA（Dynamic Resource Allocation）](https://kubernetes.io/blog/2025/09/01/kubernetes-v1-34-dra-updates/) 相关工作的推进，云原生社区正在为一个「可扩展、可移植的 AI 运行在开放基础设施之上」的未来打地基。

> 💡 **译注**：为什么 CNCF 要用双对数坐标画气泡图？项目之间的 commit 数、PR 数往往相差三到四个数量级，线性坐标会把小项目全部压成贴近原点的一个点，看不出差别。取对数后，跨越多个量级的项目能落在同一张图上有意义的相对位置上，气泡面积再额外编码「作者数」，于是「规模 × 多样性 × 协作强度」三个维度可以在一张图里同时读出来。

看到这些项目背后社区的能量，总是令人振奋。每一份贡献都算数——不管是代码、文档、组织一场 meetup，还是带着新人入门。让我们继续一起把这个未来建起来。所有[当前](https://github.com/cncf/velocity#current-reports)与[过往](https://github.com/cncf/velocity#past-reports)的报告都发布在 GitHub 上。

---

## 总结

- **判断项目健康度看信号，不看声量**：commit 频率、贡献者数量、issue/PR 总量这类可量化指标，比任何宣传都更能反映一个项目是否在真实增长。
- **Kubernetes 的位置在变**：它不再只是容器编排器，而是被重新定位为 AI 训练与推理的底座；AI Conformance Program 与 DRA 是这一转向的两个制度与技术抓手。
- **Backstage 的翻倍增长对应平台工程的落地期**：企业内部平台从「概念验证」走向「规模化供给」，正是 IDP 需求爆发的直接后果。
- **OpenTelemetry 的 35% 贡献者增长值得注意**：可观测性从「加分项」变成「必选项」，项目规模也随之进入 CNCF 第二。
- 一句话概括：2025 年的活跃度数据指向同一个结论——云原生的下一阶段，是「AI 负载 + 平台工程 + 默认可观测」三者叠加。
