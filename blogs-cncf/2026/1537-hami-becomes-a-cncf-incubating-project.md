# HAMi 成为 CNCF 孵化项目

> 原文标题：HAMi becomes a CNCF incubating project
> 原文链接：https://www.cncf.io/blog/2026/07/15/hami-becomes-a-cncf-incubating-project/
> 发布日期：2026-07-15

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，接受 HAMi 为 CNCF 孵化项目；HAMi 于 2024 年 8 月 21 日进入 Sandbox，不到两年完成晋级。
- HAMi 是面向 Kubernetes 的开源 GPU 虚拟化中间件，可把物理 GPU（或 NPU、DCU、MLU 等加速器）按显存、算力核数或设备数量切分，并在共享设备的工作负载之间实施硬隔离。
- 规模数据：550+ 贡献组织、GitHub 上 2,687 名贡献者（同比 +43%）、主仓库约 3,500 stars / 550+ forks、已发布 16 个版本，当前稳定版 v2.9.0。
- 已有 5 份 CNCF 独立案例研究，其中包括 DaoCloud 在中国大陆与香港的 10 多个数据中心、超过 10,000 张 GPU 上部署 HAMi，以及招商银行用它管理大规模异构加速器资源。
- 路线图重点：gang-scheduling、抢占（preemption）、自动扩缩容、DRA 消耗监控，以及把设备支持扩展到 AMD MI 系列与 PPU。

## 导读

这则公告的信息量不止「又一个项目晋级」：它给出的是一套可对照的判断依据——HAMi 解决的问题是 GPU 整卡分配导致的碎片化与跨厂商运维模型割裂，而它给出的答案是设备级切分加多厂商统一接口。文章用数字说明生态成熟度（贡献组织、贡献者增速、案例研究覆盖行业），再用一节列出六个核心组件，让读者能看清「虚拟化到底发生在哪一层」。最后是路线图和它与 Volcano、Koordinator、Kueue 等调度项目的关系。读完你能判断自己的 AI 平台是否到了需要考虑 GPU 共享的程度，以及 HAMi 在哪个环节接进去。

---

CNCF 技术监督委员会（TOC）已投票通过，接受 [HAMi](https://www.cncf.io/projects/hami/) 成为 CNCF 孵化项目。

## 关于 HAMi

现代 AI 基础设施团队反复撞上同一个问题：昂贵的 GPU 常常处于碎片化、低利用率状态，因为整块设备被分配给了只需要其中一小部分的作业；团队之间为稀缺加速器互相竞争；而每个硬件厂商又暴露一套不同的运维模型。要把这些异构加速器调度好，需要的是超出通用计算范畴的设备级上下文。HAMi 的解法是为 [Kubernetes](https://kubernetes.io/) 提供一个开源、云原生的 GPU 虚拟化中间件。

> 💡 **译注**：为什么 GPU 共享需要「设备级上下文」？Kubernetes 的资源模型是标量整数：`nvidia.com/gpu: 1` 表示独占一整张卡，调度器只知道「还剩几张卡」。但一张 A100 的 80GB 显存和整套算力，对一个只做小批量推理的服务来说是巨大浪费。要把它切开，调度器就必须知道「这张卡还剩多少显存、多少 SM 利用率、和哪些已有 Pod 共享同一卡」——这些信息不在原生资源模型里，只能靠扩展设备插件加自定义资源来表达，这也是 HAMi 要与 device plugin、scheduler extender 同时打交道的原因。

借助 HAMi，平台团队可以按显存、算力核数或设备数量把一块物理 GPU（或 NPU、DCU、MLU 及其他加速器）切成若干单元；在共享同一设备的工作负载之间实施硬性运行时隔离；并用 binpack、spread 和拓扑感知策略来调度 pod——全程不需要改动应用代码或现有的 Kubernetes 资源清单。HAMi 采用多厂商设计并暴露单一、一致的接口，这正是它与那些围绕单一厂商生态构建的 device-plugin 工具的区别所在。

## HAMi 的关键里程碑与生态发展

自 2024 年 8 月 21 日加入 [CNCF Sandbox](https://www.cncf.io/sandbox-projects/) 以来，HAMi 在采用度、贡献、开发和生态覆盖上都取得了显著增长。

项目目前统计到 550 个以上的贡献组织，已有 5 份独立的 CNCF 案例研究发布，记录了横跨教育、云平台与企业技术的生产使用——包括 [DaoCloud 的 HAMi 部署](https://www.cncf.io/case-studies/daocloud/)（覆盖中国大陆与香港 10 多个数据中心的 10,000 多张 GPU），以及[招商银行对该项目的使用](https://www.cncf.io/case-studies/china-merchants-bank/)（用于规模化地管理多种加速器资源）。项目显示出很强的社区关注度：主仓库约 3,500 个 GitHub stars、550 多个 forks。

HAMi 的贡献者基数出现过爆发式增长，GitHub 上累计 2,687 名贡献者，同比增幅达 43%。维护者分布在多家公司（包括 dynamia.ai 和 NVIDIA）以及独立开发者之中，这体现了 CNCF 孵化所要求的厂商中立治理。HAMi 已发布 16 个版本，[当前稳定版为 v2.9.0](https://project-hami.io/blog/hami-v2-9-0-release)。

HAMi 持续加深在 CNCF 生态中的连接：与 [Volcano](https://www.cncf.io/projects/volcano/) 集成以支持面向批处理的 AI 调度，与 [Koordinator](https://www.cncf.io/projects/koordinator/) 集成以支持 GPU 共享工作流，同时保持与默认 Kubernetes 调度路径兼容。维护者已讨论与 [Kueue](https://kueue.sigs.k8s.io/) 等项目进一步集成，以构建更完整的云原生 AI 基础设施栈。

> "2024 年我参加 KubeCon Paris 时，HAMi 刚刚开源。我记得当时希望有一天它能像活动上展示的其他项目一样开放、有活力。两年时间一晃而过，HAMi 已经成长为被认可的 CNCF 孵化项目，并拥有国际化的社区。这一切离不开每一位贡献者、每一位用户以及 CNCF 宝贵支持的付出。展望未来，HAMi 不只是一个中间件——它希望成为各类异构设备的最佳实践中心。我们期待你持续关注，并成为后续旅程的一部分。"
>
> —— **Mengxuan Li**，HAMi 维护者

> "看到 HAMi 进入孵化阶段，我们所有人都感到骄傲。HAMi 现在支持数十种异构 GPU，并成长为一个拥有数百名贡献者和数百个最终用户的全球社区。让这个里程碑有意义的不仅是技术，还有它背后真实的生态势能。我们很期待与更广泛的社区继续共建。"
>
> —— **Xiao Zhang**，HAMi 维护者

[CNCF 技术监督委员会](https://www.cncf.io/people/technical-oversight-committee/)（TOC）为云原生社区提供技术领导力。它定义并维护基金会的技术愿景，批准新项目，并在各成熟度级别上对项目进行指导。TOC 还负责在整体生态中对齐项目、制定跨领域标准与最佳实践，并与最终用户合作以确保长期可持续性。作为其章程的一部分，TOC 在项目满足孵化要求、并继续向毕业推进的过程中对项目进行评估与支持。

> "HAMi 解决了一个真实的问题：以跨厂商可用的方式在 Kubernetes 上调度与共享加速器资源。自进入 Sandbox 以来，项目建立了多厂商的贡献者基础，并在 AI 工作负载于 Kubernetes 上规模化这一最重要的基础设施挑战上取得了技术进展。TOC 很高兴看到 HAMi 达到孵化阶段，并将继续支持项目与更广泛的云原生 AI 生态一同成熟。"
>
> —— **Karena Angell**，CNCF TOC Sponsor

## HAMi 的主要组件

HAMi 由若干组件构成：

- **Mutating Webhook：** 拦截提交到 Kubernetes API server 的 pod，为请求虚拟化设备的工作负载重写调度器字段与资源请求。
- **Scheduler Extender：** 使用 binpack、spread 与拓扑感知的放置策略，对 pod 做过滤、打分，并绑定到节点与设备。
- **Device Plugins：** 厂商相关的插件，向 Kubernetes 注册加速器，并为容器分配分数化的设备资源。
- **HAMi-Core：** 容器内的虚拟化层，对 GPU 显存与算力施加硬性运行时限制，在 NVIDIA 设备上通过拦截原生 CUDA driver 实现。
- **HAMi-WebUI：** 用于集群与设备管理的可视化界面，让运维者看清整个机群的分配与利用率。
- **可观测层：** 一个兼容 [Prometheus](https://www.cncf.io/projects/prometheus/) 的 metrics 端点，以及 Grafana 仪表盘示例，用于在集群范围内监控加速器使用情况。

下图是这些组件在一次 pod 创建中的流转，切分额度与硬隔离由不同组件负责：

{{< figure src="/images/posts/cncf/1537-hami-becomes-a-cncf-incubating-project/01-scheduling-path.svg"
    caption="HAMi 的调度路径：webhook 先改写 pod 的 schedulerName 与资源请求，scheduler extender 负责选节点与选设备，device plugin 把额度登记给 kubelet，真正的显存/算力硬限制由容器内的 HAMi-Core 拦截 CUDA driver 实施。" >}}

关键点在于「切分」与「硬隔离」是两件事：Device Plugin 负责把一块物理卡拆成可分配的额度并登记给 Kubernetes，而真正阻止容器超出自己那份显存与算力的，是容器内 HAMi-Core 对 CUDA driver 调用链的拦截。

## HAMi 的路线图

HAMi 团队聚焦于若干关键增强，包括高级调度特性：gang-scheduling、抢占（preemption）与自动扩缩容。项目维护者同时承诺提供 DRA 消耗监控的方案。

此外，团队正在把设备支持扩展到 AMD MI 系列与 PPU，并期待与 CNCF 旗下其他调度项目更深入地协作，例如 [KAI-scheduler](https://www.cncf.io/projects/kai-scheduler/)、[Koordinator](https://www.cncf.io/projects/koordinator/)、[Kueue](https://kueue.sigs.k8s.io/)、[llm-d](https://llm-d.ai/docs/getting-started) 与 [Volcano](https://www.cncf.io/projects/volcano/)。

查看完整项目路线图：<https://github.com/Project-HAMi/HAMi/issues/1889>

作为 CNCF 托管的项目，HAMi 属于一个与其技术利益一致的中立基金会，也属于更大的 Linux Foundation——后者提供治理、市场支持与社区外联。HAMi 加入了这些孵化阶段的技术项目：Backstage、Buildpacks、Chaos Mesh、Container Network Interface (CNI)、Contour、Cortex、CubeFS、Emissary-Ingress、gRPC、in-toto、Keptn、Keycloak、KubeEdge、Kubeflow、KubeVela、KubeVirt、Litmus、Longhorn、NATS、Notary、OpenFeature、OpenKruise、OpenMetrics、Operator Framework、Thanos 与 Volcano。关于各成熟度级别的要求，请访问 [CNCF Graduation Criteria](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

想了解更多 HAMi 的信息，请访问 [project-hami.io](https://project-hami.io/)、浏览 [GitHub 仓库](https://github.com/Project-HAMi/HAMi)，或加入 [Discord](https://discord.gg/Amhy7XmbNq) 社区。

---

## 总结

- **晋级路径**：Sandbox（2024-08-21）→ Incubating（2026-07）。对想评估项目成熟度的团队来说，这个节奏和同期 550+ 贡献组织、5 份独立案例研究是同一组证据。
- **它解决的边界很清晰**：AI 训练/推理作业申请整卡导致碎片化，加上每个厂商一套运维模型。HAMi 用「按显存/算力/设备数切分 + 统一接口」把这两件事一起处理，且不改应用代码和现有资源清单。
- **别把它当成调度器替代品**：HAMi 走 Scheduler Extender + Mutating Webhook 路线，保持与默认 Kubernetes 调度路径兼容；需要更复杂能力时是与 Volcano / Koordinator / Kueue 组合，而非替换。
- **隔离的实现在容器内**：账面切分由 Device Plugin 完成，真正的硬限制靠 HAMi-Core 拦截 CUDA driver；这也意味着它的支持范围与厂商驱动版本强相关。
- **下一步值得盯的三件事**：gang-scheduling 与抢占（决定它能否承载训练任务）、DRA 消耗监控（决定它能否与新出的 DRA 生态共存）、AMD MI 系列与 PPU 支持（决定多厂商承诺的实际覆盖面）。
