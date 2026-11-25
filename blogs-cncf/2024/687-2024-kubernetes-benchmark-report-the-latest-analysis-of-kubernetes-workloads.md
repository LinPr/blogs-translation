# 2024 Kubernetes 基准报告：Kubernetes 工作负载的最新分析

> 原文标题：2024 Kubernetes Benchmark Report: the latest analysis of Kubernetes workloads
> 原文链接：https://www.cncf.io/blog/2024/01/26/2024-kubernetes-benchmark-report-the-latest-analysis-of-kubernetes-workloads/
> 发布日期：2024-01-26

---

## 核心要点

- Fairwinds 分析了 **33 万+** 个工作负载（2022 年 10 万+、2023 年 15 万+），覆盖数百家组织；结论是效率与可靠性显著改善，但仍有大面积的配置欠账。
- 成本效率：**37%** 的组织有 **50% 以上**工作负载需要容器规格调整（rightsizing）；同时 **57%** 的组织待调整比例已降到 **10% 以内**。
- 可靠性：约 **65%** 的组织缺少 liveness / readiness 探针；**55%** 的组织有超过 **21%** 的工作负载缺少副本（replicas）。
- 可靠性指标确有进步：缺 CPU requests 的组织占比从 2023 年的 **78%** 降到 **67%**；**30%** 的组织受缺副本影响的工作负载已低于 10%。
- 安全：**28%** 的组织有超过 **90%** 的工作负载以不安全的能力（capabilities）运行，比 2023 年的 **33%** 有改善；**70%** 的组织有 **11% 以上**工作负载使用过期的 Helm chart。

## 导读

这是一份第三方基准报告的要点摘要，回答的问题是「我的 Kubernetes 配置在同行里算什么水平」。Fairwinds 累计扫描了 33 万个工作负载，按成本效率、可靠性、安全三条主线统计，并把 2024 年数据与 2023 年做对比。读这份摘要能拿到两组信息：一是行业整体水位（例如近三分之二的组织没有探针，这是可靠性最大的单点欠账），二是进步的速度（缺 CPU requests 的比例一年降了 11 个百分点）。需要注意的是，报告按「有多少比例的组织受影响」来表述，而不是「有多少工作负载有问题」，两者不能混用。

---

*本文为会员投稿，原文首发于 [Fairwinds 博客](https://www.fairwinds.com/blog/2024-kubernetes-benchmark-report-kubernetes-workload-analysis)，作者 Joe Pelletier。*

[Kubernetes](https://kubernetes.io/) 的采用持续增长，使组织能够自动化容器化应用的部署、管理与伸缩。随着这一进程，DevOps、平台工程与开发团队越来越关注其工作负载的可靠性、安全性与成本效率。Fairwinds 于 2022 年创建 Kubernetes 基准报告，分析了 **10 万+** 个 Kubernetes 工作负载。目标是帮助组织理解自身的容器配置、常见的改进方向，并与同行结果做对比。2023 年的报告分析了 **15 万+** 个工作负载，并把数据与前一年对比，分析变化趋势。在 [2024 Kubernetes 基准报告](https://www.fairwinds.com/news/2024-kubernetes-benchmark-report)中，Fairwinds 分析了 **33 万+** 个工作负载，审阅了数百家组织的数据。[最新报告](https://www.fairwinds.com/kubernetes-config-benchmark-report)显示，Kubernetes 用户在工作负载效率与可靠性上有显著改善，但仍存在改进空间。

## 2024 年 Kubernetes 的主要关注点

一致地应用策略来管理 Kubernetes 的成本效率、可靠性与安全性，仍然是[云原生用户](https://www.cncf.io/)的首要关注。既然已经建起了 Kubernetes 环境、并把更多工作负载部署到生产环境，开发与平台团队现在想知道的是：自己的配置和同行相比如何，以及怎么改进。

基准数据表明，许多组织已经取得显著改善，部分原因是能够自动识别错误配置并给出可执行建议的软件被更广泛地采用。合适的方案能帮助这些组织对齐[最佳实践](https://www.fairwinds.com/blog/intro-kubernetes-best-practices)，把受成本效率、可靠性与安全配置影响的工作负载比例降到最低。阅读[最新的 Kubernetes 基准报告](https://www.fairwinds.com/kubernetes-config-benchmark-report)，找出在哪些地方投入时间与资金改进配置最划算。

## 成本效率

随着组织寻求掌控云成本，基准报告显示 **37%** 的组织有 **50% 或更多**的工作负载需要容器规格调整（rightsizing）以改善成本效率。随着容器使用越来越普遍，组织正意识到 rightsizing 必须成为工作流的一部分。团队必须判断单个容器是否需要调整规格；若需要，开发者需要知道如何做出有依据的调整决策，以及如何最好地实施。[Fairwinds Insights](https://www.fairwinds.com/insights) 让平台工程师能够调整应用资源规格：识别被浪费的计算资源，并获得准确、可执行、易于落地的资源建议。

## **可靠性**

可靠性对生产环境中的应用与服务至关重要，但关键的 Kubernetes 配置问题往往难以处理。开发团队常常难以确定每个应用该给什么值。最新分析显示，约 **65%** 的组织缺少 [liveness 与 readiness 探针](https://www.fairwinds.com/blog/a-guide-to-understanding-kubernetes-liveness-probes-best-practices)，影响了整体可靠性。

**55%** 的组织有超过 **21%** 的工作负载缺少副本（replicas），这是个问题，因为副本有助于维持容器的稳定性与高可用性。**30%** 的组织有改善，其受影响工作负载低于 **10%**。

今年，**67%** 的组织有超过 **11%** 的工作负载受缺少 CPU requests 影响，低于 2023 年的 **78%**。设置 CPU request 限制可以通过保证 Pod 获得所需资源来提升可靠性。

## 安全

Kubernetes 众所周知默认并不安全，需要审阅配置以识别潜在安全问题。最新报告显示，**28%** 的组织有超过 **90%** 的工作负载以不安全的能力（capabilities）运行，低于 2023 年的 **33%**。

另一个重要的安全设置与运行过期的 Helm chart 有关。最新数据显示，**70%** 的组织有 **11% 或更多**的工作负载使用过期的 Helm chart 运行，这可能导致缺失关键安全补丁。今年基准报告覆盖的安全配置包括：

- 不安全的 capabilities
- 可写文件系统
- 允许提权（privilege escalation allowed）
- 以特权模式运行（runs as privileged）
- 允许以 root 运行
- 镜像漏洞
- 未扫描的镜像
- 过期的 Helm chart
- 过期的容器镜像
- API 版本已废弃
- NSA 加固检查
- 缺少网络策略（network policy）
- 缺少 PodDisruptionBudget
- 未设置 priority class

> 💡 **译注**：这份清单里的「缺少网络策略」「缺少 PDB」「未设 priority class」三项最容易被当成「有更好、没有也行」，但它们决定了故障时的行为：没有 network policy，横向移动不受阻；没有 PDB，节点排空（drain）或集群升级时副本可能被一次性清空；没有 priority class，节点资源吃紧时最先被驱逐的往往正是你最不能停的负载。基准报告把它们和「以 root 运行」并列，是因为它们都属同一类问题——配置的默认值对企业是错的，而默认值恰好是大多数人的实际状态。

## 成本效率（续）

谈到[成本效率](https://www.fairwinds.com/kubernetes-cost-optimization)，许多组织已经在设置 CPU requests 与 limits。2024 年，**57%** 的组织需要 rightsizing 的工作负载在 **10% 或更少**。最新基准还显示，**30%** 的组织需要容器 rightsizing 来提升效率，说明对许多人来说仍有改进空间。

## 2024 Kubernetes 基准报告的主要结论

容器与 Kubernetes 能为企业带来显著收益，但如果不理解这些关键配置、也不知道如何恰当设置，就很难驾驭 Kubernetes 固有的复杂性。这份报告帮你识别 Kubernetes 中潜在的配置错误，以及它们在未来一年里对你工作负载可靠性、安全性与成本效率可能造成的影响。

[立刻阅读 2024 Kubernetes 基准报告。](https://www.fairwinds.com/kubernetes-config-benchmark-report)

[**了解如何在不牺牲可伸缩性与可靠性的前提下管理 Kubernetes 支出！**](https://www.fairwinds.com/cs/c/?cta_guid=93f2801c-8254-4ab6-871f-63d86270a57e&signature=AAH58kGObqQyCDetlI5K6WHoo4Lr5ly24g&pageId=152596679842&placement_guid=189bb11c-f3ea-4b95-b7de-7f05592c2e8e&click=95e336fc-ca45-4239-bc4a-2116cef18e7f&hsutk=a1c7b4ecc93c775530cbe655d0dacc37&canon=https%3A%2F%2Fwww.fairwinds.com%2Fblog%2F2024-kubernetes-benchmark-report-kubernetes-workload-analysis&portal_id=2184645&redirect_url=APefjpG4fGVCGGW9XxmA-Dfk9Qru4XsxFZ4YvI7fC370Sq6npPSYjEPhV1wUaN2wi9ZLc_8hePPRPcDi7rLvPFpB46ovH4w7lQiDhWzw4wrtWHRs6tBfkLRhkWudFZkn73y6lzKIspG_HireRVMWw7Zqs6qmNfLeBHimE0MA_CxuqdtR0fqmzQQ&__hstc=91154437.a1c7b4ecc93c775530cbe655d0dacc37.1706016892652.1706016892652.1706016892652.1&__hssc=91154437.1.1706016892652&__hsfp=87422087&contentType=blog-post)

---

## 总结

- **看增量比看绝对值更有用**：缺 CPU requests 的组织从 78% 降到 67%、不安全 capabilities 从 33% 降到 28%，说明自动化的错误配置检测确实在起作用；一年 5–11 个百分点，是这类工具带来的现实改善速度。
- **探针是覆盖面最广的单点欠账**：65% 的组织缺少 liveness / readiness 探针（口径是「组织是否缺」，不是「多少工作负载缺」）。探针本身不额外消耗资源，属于纯配置项，是投入产出比最高的一类修复。
- **副本数被系统性忽视**：55% 的组织有超过 21% 的工作负载缺副本，直接影响节点故障与滚动升级时的可用性；配合 PDB 才构成完整的高可用配置。
- **成本效率呈现两极分化**：57% 的组织已把待调整工作负载压到 10% 以内，但仍有 37% 的组织超过一半工作负载需要 rightsizing。差距不在工具，而在于 rightsizing 是否进入了日常交付流程。
- **安全项最容易被默认值拖累**：Kubernetes 默认不安全，capabilities、可写文件系统、以 root 运行、过期 Helm chart 都是「不主动管就一定是错的」配置，需要策略化（如准入控制）而非靠人工评审。
- 需要留意口径：报告多以「有多少比例的组织受影响」表述，与「有多少比例的工作负载有问题」不是同一个量，跨年对比时不能混用。
